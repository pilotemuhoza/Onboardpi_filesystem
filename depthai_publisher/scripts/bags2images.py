#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright 2016 Massachusetts Institute of Technology

"""Extract images from a rosbag at 5 FPS.
Example use:  python3 bags2images.py '/home/user/2023-07-31-14-30-34.bag' ~/Desktop/testOutFrames /depthai_node/image/raw
"""

import os
import argparse

import cv2

import rosbag
from sensor_msgs.msg import Image, CompressedImage
from cv_bridge import CvBridge

def main():
    """Extract a folder of images from a rosbag at 5 FPS.
    """
    parser = argparse.ArgumentParser(description="Extract images from a ROS bag at 5 FPS.")
    parser.add_argument("bag_file", help="Input ROS bag.")
    parser.add_argument("output_dir", help="Output directory.")
    parser.add_argument("image_topic", help="Image topic.")

    args = parser.parse_args()

    print ("Extract images from %s on topic %s into %s at 5 FPS" % (args.bag_file,
                                                                   args.image_topic, args.output_dir))

    bag = rosbag.Bag(args.bag_file, "r")
    bridge = CvBridge()
    count = 0
    saved_count = 0
    
    target_fps = 5
    frame_interval = 1.0 / target_fps
    last_saved_time = None
    
    for topic, msg, t in bag.read_messages(topics=[args.image_topic]):
        current_time = t.to_sec()
        
        if last_saved_time is None or (current_time - last_saved_time) >= frame_interval:
            cv_img = bridge.compressed_imgmsg_to_cv2(msg, "bgr8")
            
            cv2.imwrite(os.path.join(args.output_dir, "2frame%06i.jpg" % saved_count), cv_img)
            print ("Wrote image %i" % saved_count)
            
            saved_count += 1
            last_saved_time = current_time
        
        count += 1

    bag.close()
    print("Total frames processed: %i, frames saved: %i" % (count, saved_count))

    return

if __name__ == '__main__':
    main()