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

class ArucoDetector():
    frame_sub_topic = '/camera/raw_image'
    #frame_sub_topic = '/depthai_node/image/compressed'
    
    def __init__(self):
        # New-style dictionary and parameters
        self.dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_100)
        # In your aruco_subscriber.py, line 26:
        # For OpenCV 4.2.0 - use old API only
        self.parameters = cv2.aruco.DetectorParameters_create()

        self.aruco_pub = rospy.Publisher(
            '/processed_aruco/image/compressed', CompressedImage, queue_size=10)
        self.tfbr = tf2_ros.TransformBroadcaster()
        self.survey_alt = rospy.get_param('surveyAlt', 2)
        # Publisher for target_msgs
        self.pub_found = rospy.Publisher('/emulated_uav/target_found', target_msgs, queue_size=10)
     
        self.br = CvBridge()

        if not rospy.is_shutdown():
            self.frame_sub = rospy.Subscriber(
                #self.frame_sub_topic, CompressedImage, self.img_callback)
                self.frame_sub_topic, Image, self.img_callback)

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
        center_x = x - (width // 2)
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
        groundWidth = 2 * self.survey_alt * math.tan(math.radians(HFOV / 2))
        cmpp = groundWidth * 100 / res_x
        return cmpp / 100 * coordinate
    
    def find_aruco(self, frame):
        # Get frame dimensions
        height, width = frame.shape[:2]
        
        marker_corners, marker_ids, _ = cv2.aruco.detectMarkers(
            frame, self.dictionary, parameters=self.parameters)

        if marker_ids is not None:
            for (marker_corner, marker_id) in zip(marker_corners, marker_ids):
                corners = marker_corner.reshape((4, 2))
                (top_left, top_right, bottom_right, bottom_left) = corners

                # Convert corner coordinates for drawing (still need image coordinates for OpenCV)
                top_right_draw = tuple(map(int, top_right))
                bottom_right_draw = tuple(map(int, bottom_right))
                bottom_left_draw = tuple(map(int, bottom_left))
                top_left_draw = tuple(map(int, top_left))

                # Calculate center in center-origin coordinate system
                center_x, center_y = self.centerCoordinate(corners, width, height)

                # Convert center back to image coordinates for drawing
                center_x_draw, center_y_draw = self.center_to_image_coordinates(center_x, center_y, width, height)

                # Draw the ArUco marker outline
                cv2.line(frame, top_left_draw, top_right_draw, (0, 255, 0), 2)
                cv2.line(frame, top_right_draw, bottom_right_draw, (0, 255, 0), 2)
                cv2.line(frame, bottom_right_draw, bottom_left_draw, (0, 255, 0), 2)
                cv2.line(frame, bottom_left_draw, top_left_draw, (0, 255, 0), 2)

                # Draw center point
                cv2.circle(frame, (center_x_draw, center_y_draw), 5, (0, 0, 255), -1)
                
                # Convert to meters (now using center-origin coordinates)
                center_x_m = self.pixeltoM(center_x)
                center_y_m = self.pixeltoM(center_y)
                
                # Enhanced logging with center-origin coordinates
                rospy.loginfo(f"Aruco ID: {marker_id[0]} | Center (center-origin px): ({center_x},{center_y})")
                rospy.loginfo(f"Aruco ID: {marker_id[0]} | Center (m): ({center_x_m:.3f},{center_y_m:.3f})")
                
                # SIMPLIFIED: Always publish every detection, no filtering here
                time_found = rospy.Time.now()
                
                t = TransformStamped()
                t.header.stamp = time_found
                t.header.frame_id = camera_name
                t.child_frame_id = f"aruco_{marker_id[0]}"

                # Use the center-origin coordinates in meters for the transform
                t.transform.translation.x = -center_x_m  # Negative because camera frame convention
                t.transform.translation.y = center_y_m   # Positive Y is upward in our system
                t.transform.translation.z = self.survey_alt - 0.15
                t.transform.rotation.x = 0.0
                t.transform.rotation.y = 0.0
                t.transform.rotation.z = 0.0
                t.transform.rotation.w = 1.0
                
                self.tfbr.sendTransform(t)
                
                # Create and publish target_msgs message
                target_msg = target_msgs()
                target_msg.header.stamp = time_found
                target_msg.header.frame_id = camera_name
                target_msg.target_id = marker_id[0]
                target_msg.target_type = "aruco"
                
                self.pub_found.publish(target_msg)
                
        return frame

    def publish_to_ros(self, frame):
        msg_out = CompressedImage()
        msg_out.header.stamp = rospy.Time.now()
        msg_out.format = "jpeg"
        msg_out.data = np.array(cv2.imencode('.jpg', frame)[1]).tobytes()
        self.aruco_pub.publish(msg_out)


def main():
    rospy.init_node('EGB349_vision', anonymous=True)
    rospy.loginfo("Processing images...")
    ArucoDetector()
    rospy.spin()