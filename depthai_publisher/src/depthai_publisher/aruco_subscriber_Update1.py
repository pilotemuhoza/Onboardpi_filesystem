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

# Import your custom message
from depthai_publisher.msg import target_msgs

camera_name = "camera"
target_name = "target"

class ArucoDetector():
    frame_sub_topic = '/camera/raw_image'
    # frame_sub_topic = '/depthai_node/image/compressed'
    
    def __init__(self):
        # Legacy OpenCV ArUco API (compatible with older versions)
        self.dictionary = cv2.aruco.Dictionary_get(cv2.aruco.DICT_5X5_100)
        self.parameters = cv2.aruco.DetectorParameters_create()

        self.aruco_pub = rospy.Publisher(
            '/processed_aruco/image/compressed', CompressedImage, queue_size=10)
        self.tfbr = tf2_ros.TransformBroadcaster()
        
        # Publisher for target_msgs
        self.pub_found = rospy.Publisher('/emulated_uav/target_found', target_msgs, queue_size=10)
     
        self.br = CvBridge()

        # REMOVED: Don't publish in __init__, let main() handle it
        # COMMENTED OUT: Real camera subscriber for simulation testing
        # if not rospy.is_shutdown():
        #     self.frame_sub = rospy.Subscriber(
        #         #self.frame_sub_topic, CompressedImage, self.img_callback)
        #         self.frame_sub_topic, Image, self.img_callback)

    def img_callback(self, msg_in):
        try:
            #frame = self.br.compressed_imgmsg_to_cv2(msg_in, "bgr8")
            frame = self.br.imgmsg_to_cv2(msg_in, "bgr8")
            frame = np.array(frame, copy=True)
        except CvBridgeError as e:
            rospy.logerr(e)
            return

        aruco = self.find_aruco(frame)
        self.publish_to_ros(aruco)
    
    def image_to_center_coordinates(self, x, y, width, height):
        """
        Convert from image coordinates (top-left origin) to center coordinates.
        Center of frame becomes (0, 0), top-right is positive quadrant.
        
        Args:
            x, y: coordinates in image space (top-left origin)
            width, height: frame dimensions
        
        Returns:
            center_x, center_y: coordinates with center as origin
        """
        center_x = x - (width // 2) # // is floor division we will need to check this
        center_y = (height // 2) - y  # Flip Y axis so positive is upward
        return center_x, center_y
    
    def center_to_image_coordinates(self, center_x, center_y, width, height):
        """
        Convert from center coordinates back to image coordinates for drawing.
        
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
        Calculate center coordinate of ArUco marker in center-origin coordinate system.
        """
        # Calculate center in image coordinates first
        center_x_img = int((corners[0][0] + corners[1][0] + corners[2][0] + corners[3][0]) / 4)
        center_y_img = int((corners[0][1] + corners[1][1] + corners[2][1] + corners[3][1]) / 4)
        
        # Convert to center-origin coordinates
        center_x, center_y = self.image_to_center_coordinates(center_x_img, center_y_img, width, height)
        return center_x, center_y
    
    def pixeltoM(self, coordinate):
        """
        Convert pixel coordinate to meters.
        Note: This now works with center-origin coordinates.
        """
        HFOV = 42.61  # degrees
        res_x = 416
        survey_alt = rospy.get_param('surveyAlt', 1.85)
        groundWidth = 2 * survey_alt * math.tan(math.radians(HFOV / 2))
        cmpp = groundWidth * 100 / res_x
        return cmpp / 100 * coordinate
    
    def publish_test_marker_transform(self, marker_id=69):
        """
        Publish a test ArUco marker transform at position (0,0) directly under the camera
        for testing tf2_listener subscription without needing real camera feed.
        """
        # Test marker is positioned at (0,0) pixels which corresponds to (0,0) meters
        center_x_center = 0  # Center of camera view
        center_y_center = 0  # Center of camera view
        
        # Convert to meters (center coordinates are 0,0 so result will be 0,0)
        center_x_m = self.pixeltoM(center_x_center)  # Should be 0
        center_y_m = self.pixeltoM(center_y_center)  # Should be 0
        
        # Log the test marker
        rospy.loginfo(f"SIMULATION TEST Aruco ID: {marker_id} | Center (center-origin px): ({center_x_center},{center_y_center})")
        rospy.loginfo(f"SIMULATION TEST Aruco ID: {marker_id} | Center (m): ({center_x_m:.3f},{center_y_m:.3f})")
        
        # Publish transform for test marker
        time_found = rospy.Time.now()
        
        t = TransformStamped()
        t.header.stamp = time_found
        t.header.frame_id = camera_name
        t.child_frame_id = target_name  # Use "target" to match tf2_listener

        # Test marker is at center (0,0) directly under camera
        t.transform.translation.x = -center_x_m  # Should be 0 (directly under camera)
        t.transform.translation.y = center_y_m   # Should be 0 (directly under camera)
        t.transform.translation.z = 1.5 - 0.15  # Distance from camera to target (survey_alt - camera_offset)
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = 0.0
        t.transform.rotation.w = 1.0
        
        # Send the transform to tf2
        self.tfbr.sendTransform(t)
        
        # Create and publish target_msgs message
        target_msg = target_msgs()
        target_msg.header.stamp = time_found
        target_msg.header.frame_id = camera_name
        target_msg.target_id = marker_id
        target_msg.target_type = "aruco"
        
        self.pub_found.publish(target_msg)
        
        rospy.loginfo(f"Published test transform and target_found message for marker ID {marker_id}")
    
    def find_aruco(self, frame):
        # Get frame dimensions
        height, width = frame.shape[:2]
        
        # COMMENTED OUT: Real ArUco detection - using legacy API for older OpenCV
        # [All the real detection code remains commented out as before]
        
        return frame

    def publish_to_ros(self, frame):
        msg_out = CompressedImage()
        msg_out.header.stamp = rospy.Time.now()
        msg_out.format = "jpeg"
        msg_out.data = np.array(cv2.imencode('.jpg', frame)[1]).tobytes()
        self.aruco_pub.publish(msg_out)


def main():
    rospy.init_node('EGB349_vision', anonymous=True)
    rospy.loginfo("SIMULATION MODE: Publishing test ArUco marker transforms...")
    
    # Create detector but don't start any timers
    detector = ArucoDetector()
    
    # Give ROS time to set up publishers
    rospy.sleep(1.0)
    
    # Publish the test marker once
    detector.publish_test_marker_transform()
    
    rospy.loginfo("Test marker published, exiting...")

if __name__ == '__main__':
    main()