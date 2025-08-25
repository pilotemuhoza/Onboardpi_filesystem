#!/usr/bin/env python3

import cv2
import rospy
from sensor_msgs.msg import CompressedImage, Image, CameraInfo
from cv_bridge import CvBridge
import depthai as dai
import numpy as np

class DepthaiCamera():
    # Output (square) preview size
    res = [416, 416]  # [width, height]
    fps = 20.0

    pub_topic = '/depthai_node/image/compressed'
    pub_topic_raw = '/depthai_node/image/raw'
    pub_topic_cam_inf = '/depthai_node/camera/camera_info'
    frame_id = "camera_frame"  # use the same for Image and CameraInfo

    # --- Base calibration (for 640x480) ---
    fx_640 = 615.381
    fy_640 = 615.381
    cx_640 = 320.0
    cy_640 = 240.0
    D_base = [-0.10818, 0.12793, 0.00000, 0.00000, -0.04204]  # plumb_bob

    def __init__(self):
        self.pipeline = dai.Pipeline()

        # ROS publishers
        self.pub_image = rospy.Publisher(self.pub_topic, CompressedImage, queue_size=10)
        self.pub_image_raw = rospy.Publisher(self.pub_topic_raw, Image, queue_size=10)
        self.pub_cam_inf = rospy.Publisher(self.pub_topic_cam_inf, CameraInfo, queue_size=10)

        rospy.loginfo("Publishing images to rostopic: {}".format(self.pub_topic))
        self.br = CvBridge()
        rospy.on_shutdown(lambda: self.shutdown())

    def _make_corrected_camera_info(self, stamp):
        """
        Fix K/P for 416x416 when the sensor was calibrated at 640x480
        and the preview is a center-crop (640x480 -> 480x480) then resize (-> 416x416).
        """
        # 1) Center-crop 640x480 to 480x480 (offset +80 in x)
        off_x = 80.0
        off_y = 0.0
        cx_crop = self.cx_640 - off_x   # 320 - 80 = 240
        cy_crop = self.cy_640 - off_y   # 240 - 0   = 240

        # 2) Resize 480 -> 416 (square)
        s = 416.0 / 480.0               # 0.866666...

        fx = self.fx_640 * s            # ≈ 533.333
        fy = self.fy_640 * s            # ≈ 533.333
        cx = cx_crop * s                # 240 * s = 208
        cy = cy_crop * s                # 208

        info = CameraInfo()
        info.header.stamp = stamp
        info.header.frame_id = self.frame_id
        info.height = self.res[1]       # 416
        info.width  = self.res[0]       # 416
        info.distortion_model = "plumb_bob"
        info.D = list(self.D_base)

        # Identity rectification for monocular
        info.R = [1.0, 0.0, 0.0,
                  0.0, 1.0, 0.0,
                  0.0, 0.0, 1.0]

        # Intrinsic matrix K
        info.K = [fx, 0.0, cx,
                  0.0, fy, cy,
                  0.0, 0.0, 1.0]

        # Projection matrix P (no stereo baseline)
        info.P = [fx, 0.0, cx, 0.0,
                  0.0, fy, cy, 0.0,
                  0.0, 0.0, 1.0, 0.0]

        # No binning/ROI used here
        info.binning_x = 0
        info.binning_y = 0
        info.roi.x_offset = 0
        info.roi.y_offset = 0
        info.roi.width = 0
        info.roi.height = 0
        info.roi.do_rectify = False

        return info

    def rgb_camera(self):
        cam_rgb = self.pipeline.createColorCamera()
        # DepthAI setPreviewSize expects (width, height)
        cam_rgb.setPreviewSize(self.res[0], self.res[1])
        cam_rgb.setInterleaved(False)
        cam_rgb.setFps(self.fps)

        # Control (not strictly needed for this fix, but keep original structure)
        ctrl_in = self.pipeline.createXLinkIn()
        ctrl_in.setStreamName("cam_ctrl")
        ctrl_in.out.link(cam_rgb.inputControl)

        xout_rgb = self.pipeline.createXLinkOut()
        xout_rgb.setStreamName("video")
        cam_rgb.preview.link(xout_rgb.input)

    def run(self):
        self.rgb_camera()

        with dai.Device(self.pipeline) as device:
            video = device.getOutputQueue(name="video", maxSize=1, blocking=False)

            while not rospy.is_shutdown():
                frame_dai = video.get()
                if frame_dai is None:
                    continue

                frame = frame_dai.getCvFrame()  # numpy (H,W,3) BGR, expected 416x416
                stamp = rospy.Time.now()

                self.publish_to_ros(frame, stamp)
                # Publish corrected CameraInfo synced to the image stamp
                cam_info = self._make_corrected_camera_info(stamp)
                self.pub_cam_inf.publish(cam_info)

    def publish_to_ros(self, frame, stamp):
        # Compressed image
        
        msg_out = CompressedImage()
        msg_out.header.frame_id = "camera"
        msg_out.header.stamp = stamp
        msg_out.header.frame_id = self.frame_id
        msg_out.format = "jpeg"
        msg_out.data = np.array(cv2.imencode('.jpg', frame)[1]).tobytes()
        self.pub_image.publish(msg_out)

        # Raw image
        msg_img_raw = self.br.cv2_to_imgmsg(frame, encoding="bgr8")
        msg_img_raw.header.stamp = stamp
        msg_img_raw.header.frame_id = self.frame_id
        self.pub_image_raw.publish(msg_img_raw)

    def shutdown(self):
        cv2.destroyAllWindows()

def main():
    rospy.init_node('depthai_node')
    dai_cam = DepthaiCamera()
    dai_cam.run()
    dai_cam.shutdown()

if __name__ == "__main__":
    main()
