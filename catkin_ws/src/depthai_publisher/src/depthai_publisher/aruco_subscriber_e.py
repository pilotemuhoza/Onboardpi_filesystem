#!/usr/bin/env python3

import cv2
import rospy
from sensor_msgs.msg import CompressedImage, Image
from cv_bridge import CvBridge, CvBridgeError
from std_msgs.msg import Header
import numpy as np
import math
import tf2_ros
from std_msgs.msg import Time
from geometry_msgs.msg import TransformStamped
import random
import time

# Import your custom message
from depthai_publisher.msg import target_msgs

camera_name = "camera"
survey_alt = rospy.get_param('surveyAlt', 1.5)
class ArucoDetector():
    frame_sub_topic = '/camera/raw_image'
    #frame_sub_topic = '/depthai_node/image/compressed'
    
    def __init__(self):
        # New-style dictionary and parameters (COMMENTED OUT - not used in emulation)
        # self.dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
        # self.parameters = cv2.aruco.DetectorParameters()
        # self.detector = cv2.aruco.ArucoDetector(self.dictionary, self.parameters)

        # ROS Publishers - these publish processed images and target messages
        self.aruco_pub = rospy.Publisher(
            '/processed_aruco/image/compressed', CompressedImage, queue_size=10)
        self.tfbr = tf2_ros.TransformBroadcaster()
        
        # Publisher for target_msgs - tells other nodes when we find a target
        self.pub_found = rospy.Publisher('/emulated_uav/target_found', target_msgs, queue_size=10)
     
        # Bridge to convert between ROS images and OpenCV images
        self.br = CvBridge()

        # EMULATION VARIABLES - these control our fake marker generation
        rospy.loginfo("Generating Marker List")
        self.marker_ids = [7, 15, 23, 52, 91, 38, 64, 12, 85, 47]  # 10 pre-defined marker IDs
        self.generated_count = 0  # How many markers we've "detected" so far
        self.last_generation_time = time.time()  # Initialize with current time
        self.generation_interval = random.uniform(1, 1)  # Time until next detection (25-30 seconds)

        # EMULATION: Create fake frame dimensions (matches real camera resolution)
        self.frame_width = 416
        self.frame_height = 416

        # Start emulation timer instead of subscribing to real camera
        rospy.loginfo("Starting emulated detection timer...")
        self.timer = rospy.Timer(rospy.Duration(0.1), self.emulated_timer_callback)  # 10 Hz fake camera rate

    def emulated_timer_callback(self, event):
        """
        EMULATION: Simple timer that generates ArUco detections at random intervals.
        No real frames - just detection data.
        """
        current_time = time.time()
        
        # Check if enough time has passed AND we haven't generated all 10 markers yet
        if (self.generated_count < len(self.marker_ids) and 
            current_time - self.last_generation_time >= self.generation_interval):
            
            # Get the next marker ID from our predefined list
            marker_id = self.marker_ids[self.generated_count]
            
            # Process this "detection" through the normal pipeline
            self.process_emulated_detection(marker_id)
            
            # Update our tracking variables for next time
            self.generated_count += 1
            self.last_generation_time = current_time
            self.generation_interval = random.uniform(12, 15)  # Random 25-30 second wait for next marker
            
            rospy.loginfo(f"Detected emulated ArUco marker {marker_id} ({self.generated_count}/10)")

    def process_emulated_detection(self, marker_id):
        """
        Process a single emulated ArUco detection.
        Creates random corner data and runs it through the normal detection pipeline.
        """
        # Generate random corner positions for this marker
        margin_px = 60
        center_x_img = random.randint(margin_px, self.frame_width - margin_px)
        center_y_img = random.randint(margin_px, self.frame_height - margin_px)
        
        marker_size = random.randint(25, 50)
        half_size = marker_size // 2
        
        # Create corners in image coordinates
        corners = np.array([
            [center_x_img - half_size, center_y_img - half_size],  # top_left
            [center_x_img + half_size, center_y_img - half_size],  # top_right  
            [center_x_img + half_size, center_y_img + half_size],  # bottom_right
            [center_x_img - half_size, center_y_img + half_size]   # bottom_left
        ], dtype=np.float32)
        
        # Calculate center in center-origin coordinate system
        center_x, center_y = self.centerCoordinate(corners, self.frame_width, self.frame_height)
        
        # Convert pixel coordinates to real-world meters
        center_x_m = self.pixeltoM(center_x)
        center_y_m = self.pixeltoM(center_y)
        
        # Log the detection results
        rospy.loginfo(f"Aruco ID: {marker_id} | Center (center-origin px): ({center_x},{center_y})")
        rospy.loginfo(f"Aruco ID: {marker_id} | Center (m): ({center_x_m:.3f},{center_y_m:.3f})")
        
        # Create timestamp for this detection
        time_found = rospy.Time.now()
        
        # Create and publish TF transform (tells ROS where the marker is in 3D space)
        t = TransformStamped()
        t.header.stamp = time_found
        t.header.frame_id = camera_name
        t.child_frame_id = f"aruco_{marker_id}"

        # Set the 3D position of the marker relative to the camera
        t.transform.translation.x = -center_x_m  # Negative because of camera frame convention
        t.transform.translation.y = center_y_m   # Positive Y is upward
        t.transform.translation.z = survey_alt - 0.15   # Height calculation
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = 0.0
        t.transform.rotation.w = 1.0
        
        # Broadcast the transform to ROS
        self.tfbr.sendTransform(t)
        
        # Create and publish target message (tells other nodes we found a target)
        target_msg = target_msgs()
        target_msg.header.stamp = time_found
        target_msg.header.frame_id = camera_name
        target_msg.target_id = marker_id
        target_msg.target_type = "aruco"
        
        self.pub_found.publish(target_msg)
    
    def image_to_center_coordinates(self, x, y, width, height):
        """
        Convert from image coordinates (top-left origin) to center coordinates.
        Center of frame becomes (0, 0), top-right is positive quadrant.
        
        This is used because it's easier to work with coordinates where (0,0) 
        is the center of the image rather than the top-left corner.
        
        Args:
            x, y: coordinates in image space (top-left origin)
            width, height: frame dimensions
        
        Returns:
            center_x, center_y: coordinates with center as origin
        """
        center_x = x - (width // 2)
        center_y = (height // 2) - y  # Flip Y axis so positive is upward
        return center_x, center_y
    
    def center_to_image_coordinates(self, center_x, center_y, width, height):
        """
        Convert from center coordinates back to image coordinates for drawing.
        
        This is the reverse of the above function - used when we need to draw
        things on the image using OpenCV (which expects top-left origin).
        
        Args:
            center_x, center_y: coordinates with center as origin
            width, height: frame dimensions
        
        Returns:
            x, y: coordinates in image space (top-left origin)
        """
        x = center_x + (width // 2)
        y = (height // 2) - center_y  # Flip Y axis back
        return int(x), int(y)
        
    def centerCoordinate(self, corners, width, height):
        """
        Calculate the center point of an ArUco marker from its four corners.
        Returns the center in center-origin coordinate system.
        
        Args:
            corners: The four corner points of the marker
            width, height: Frame dimensions
            
        Returns:
            center_x, center_y: Center point in center-origin coordinates
        """
        # Calculate center by averaging all four corner positions
        center_x_img = int((corners[0][0] + corners[1][0] + corners[2][0] + corners[3][0]) / 4)
        center_y_img = int((corners[0][1] + corners[1][1] + corners[2][1] + corners[3][1]) / 4)
        
        # Convert from image coordinates to center-origin coordinates
        center_x, center_y = self.image_to_center_coordinates(center_x_img, center_y_img, width, height)
        return center_x, center_y
    
    def pixeltoM(self, coordinate):
        """
        Convert pixel coordinate to meters using camera parameters.
        
        This uses the camera's field of view and the drone's altitude to calculate
        how many meters each pixel represents on the ground.
        
        Args:
            coordinate: Distance in pixels (center-origin coordinates)
            
        Returns:
            Distance in meters
        """
        HFOV = rospy.get_param('HFOV', 42.61)  # Camera's horizontal field of view in degrees from ROS param
        res_x = self.frame_width  # Camera resolution width in pixels (matches our emulated frame)
        survey_alt = rospy.get_param('surveyAlt', 1.85)  # Drone altitude in meters
        
        # Calculate the width of ground area visible in the camera
        groundWidth = 2 * survey_alt * math.tan(math.radians(HFOV / 2))
        
        # Calculate centimeters per pixel
        cmpp = groundWidth * 100 / res_x
        
        # Convert to meters per pixel and multiply by coordinate
        return cmpp / 100 * coordinate
    
    def find_aruco(self, frame):
        """
        REMOVED - Not needed for emulation.
        Detection processing now happens directly in process_emulated_detection()
        """
        return frame

    def publish_to_ros(self, frame):
        """
        REMOVED - Not needed for emulation since we don't have real frames to publish.
        """
        pass


def main():
    """
    Main function that starts the ROS node and begins processing.
    """
    rospy.init_node('EGB349_vision', anonymous=True)
    rospy.loginfo("Processing images...")
    ArucoDetector()
    rospy.spin()  # Keep the program running and processing messages