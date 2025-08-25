#!/usr/bin/env python3

import cv2

import rospy
from sensor_msgs.msg import CompressedImage
from cv_bridge import CvBridge, CvBridgeError

import numpy as np


class ArucoDetector():
    aruco_dict = cv2.aruco.Dictionary_get(cv2.aruco.DICT_4X4_100)
    aruco_params = cv2.aruco.DetectorParameters_create()

    frame_sub_topic = '/depthai_node/image/compressed'

    def __init__(self):
        self.aruco_pub = rospy.Publisher(
            '/processed_aruco/image/compressed', CompressedImage, queue_size=10)

        self.br = CvBridge()

        if not rospy.is_shutdown():
            self.frame_sub = rospy.Subscriber(
                self.frame_sub_topic, CompressedImage, self.img_callback)

    def img_callback(self, msg_in):
        try:
            frame = self.br.compressed_imgmsg_to_cv2(msg_in)
        except CvBridgeError as e:
            rospy.logerr(e)

        aruco = self.find_aruco(frame)
        self.publish_to_ros(aruco)

        # cv2.imshow('aruco', aruco)
        # cv2.waitKey(1)

    def find_aruco(self, frame):
        (corners, ids, _) = cv2.aruco.detectMarkers(
            frame, self.aruco_dict, parameters=self.aruco_params)

        if len(corners) > 0:
            ids = ids.flatten()

            for (marker_corner, marker_ID) in zip(corners, ids):
                corners = marker_corner.reshape((4, 2))
                (top_left, top_right, bottom_right, bottom_left) = corners

                top_right = (int(top_right[0]), int(top_right[1]))
                bottom_right = (int(bottom_right[0]), int(bottom_right[1]))
                bottom_left = (int(bottom_left[0]), int(bottom_left[1]))
                top_left = (int(top_left[0]), int(top_left[1]))

                # Alternative 1: Still use centroid calculation (current implementation)
                center_x = int((top_left[0] + top_right[0] + bottom_right[0] + bottom_left[0]) / 4)
                center_y = int((top_left[1] + top_right[1] + bottom_right[1] + bottom_left[1]) / 4)
                center_point = (center_x, center_y)
                
                # Alternative 2: If you have camera calibration parameters,
                # you can use estimatePoseSingleMarkers for better accuracy
                # Uncomment and use this if you need more precise 3D positioning:
                """
                if camera_matrix is not None and dist_coeffs is not None:
                    rvecs, tvecs, _ = cv2.aruco.estimatePoseSingleMarkers(
                        [marker_corner], marker_size, camera_matrix, dist_coeffs)
                    # Draw axis for the marker
                    cv2.aruco.drawAxis(frame, camera_matrix, dist_coeffs, rvecs[0], tvecs[0], marker_size/2)
                    # The center in 3D space would be at the origin of the drawn axis
                """

                # Draw the marker outline
                cv2.line(frame, top_left, top_right, (0, 255, 0), 2)
                cv2.line(frame, top_right, bottom_right, (0, 255, 0), 2)
                cv2.line(frame, bottom_right, bottom_left, (0, 255, 0), 2)
                cv2.line(frame, bottom_left, top_left, (0, 255, 0), 2)
                
                # Draw the center point as a red circle
                cv2.circle(frame, center_point, 5, (0, 0, 255), -1)
                
                # Draw coordinates next to the center point
                cv2.putText(frame, f"({center_x}, {center_y})", 
                           (center_x + 10, center_y), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

                rospy.loginfo("Aruco detected, ID: {}, Center: (X:{}, Y:{})".format(
                    marker_ID, center_x, center_y))

                cv2.putText(frame, str(
                    marker_ID), (top_left[0], top_right[1] - 15), cv2.FONT_HERSHEY_COMPLEX, 0.5, (0, 255, 0), 2)

        return frame

    def publish_to_ros(self, frame):
        msg_out = CompressedImage()
        msg_out.header.stamp = rospy.Time.now()
        msg_out.format = "jpeg"
        msg_out.data = np.array(cv2.imencode('.jpg', frame)[1]).tostring()

        self.aruco_pub.publish(msg_out)


def main():
    rospy.init_node('EGB349_vision', anonymous=True)
    rospy.loginfo("Processing images...")

    aruco_detect = ArucoDetector()

    rospy.spin()


# Add proper entry point for direct execution
if __name__ == '__main__':
    try:
        rospy.loginfo("Starting ArUco detector directly...")
        main()
    except rospy.ROSInterruptException:
        pass
