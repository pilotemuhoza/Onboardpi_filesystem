#!/usr/bin/env python3
"""
The code is edited from docs (https://docs.luxonis.com/projects/api/en/latest/samples/Yolo/tiny_yolo/)
We add parsing from JSON files that contain configuration
"""

from pathlib import Path
import sys
import cv2
import depthai as dai
import numpy as np
import time
import argparse
import json
import blobconverter
import math
import os

import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from std_msgs.msg import Header
import tf2_ros
from geometry_msgs.msg import TransformStamped

# Import your custom message
from depthai_publisher.msg import target_msgs

# Simple one-time detection manager for Human/Bag only
survey_alt = rospy.get_param('SurveyAlt',1.5)
rospy.init_node('yolo_detector_publisher', anonymous=True)
bridge = CvBridge()
image_pub = rospy.Publisher('/yolo_detections/image', Image, queue_size=1)
raw_image_pub = rospy.Publisher('/camera/raw_image', Image, queue_size=1)

# Publishers for target detection
tfbr = tf2_ros.TransformBroadcaster()
pub_found = rospy.Publisher('/emulated_uav/target_found', target_msgs, queue_size=10)

rospy.loginfo("Publishing raw frames to topic /camera/raw_image")
rospy.loginfo("Publishing to detections to topic /yolo_detections/image")

# Constants for coordinate system
camera_name = "camera"

# Get the directory where this script is located
script_dir = os.path.dirname(os.path.abspath(__file__))

# parse arguments
parser = argparse.ArgumentParser()
parser.add_argument("-m", "--model", help="Provide model name or model path for inference",
                    default=os.path.join(script_dir, 'model2/best_openvino_2022.1_6shave.blob'), type=str)
parser.add_argument("-c", "--config", help="Provide config path for inference",
                    default=os.path.join(script_dir, 'model2/best.json'), type=str)
args = parser.parse_args()

rospy.loginfo(f"Script directory: {script_dir}")
rospy.loginfo(f"Looking for config at: {args.config}")
rospy.loginfo(f"Looking for model at: {args.model}")

# parse config
configPath = Path(args.config)
if not configPath.exists():
    rospy.logerr(f"Config file not found at: {configPath}")
    rospy.logerr(f"Current working directory: {os.getcwd()}")
    rospy.logerr(f"Script directory: {script_dir}")
    raise ValueError("Path {} does not exist!".format(configPath))

rospy.loginfo(f"Successfully found config file at: {configPath}")

with configPath.open() as f:
    config = json.load(f)
nnConfig = config.get("nn_config", {})

# parse input shape
if "input_size" in nnConfig:
    W, H = tuple(map(int, nnConfig.get("input_size").split('x')))

# extract metadata
metadata = nnConfig.get("NN_specific_metadata", {})
classes = metadata.get("classes", {})
coordinates = metadata.get("coordinates", {})
anchors = metadata.get("anchors", {})
anchorMasks = metadata.get("anchor_masks", {})
iouThreshold = metadata.get("iou_threshold", {})
confidenceThreshold = metadata.get("confidence_threshold", {}) #

print(metadata)

# parse labels
nnMappings = config.get("mappings", {})
labels = nnMappings.get("labels", {})

# get model path
nnPath = args.model
if not Path(nnPath).exists():
    print("No blob found at {}. Looking into DepthAI model zoo.".format(nnPath))
    nnPath = str(blobconverter.from_zoo(args.model, shaves = 6, zoo_type = "depthai", use_cache=True))

rospy.loginfo(f"Using model: {nnPath}")

# sync outputs
syncNN = True

# Create pipeline
pipeline = dai.Pipeline()

# Define sources and outputs
camRgb = pipeline.create(dai.node.ColorCamera)
detectionNetwork = pipeline.create(dai.node.YoloDetectionNetwork)
xoutRgb = pipeline.create(dai.node.XLinkOut)
nnOut = pipeline.create(dai.node.XLinkOut)

xoutRgb.setStreamName("rgb")
nnOut.setStreamName("nn")

# Properties
camRgb.setPreviewSize(W, H)

camRgb.setResolution(dai.ColorCameraProperties.SensorResolution.THE_1080_P)
camRgb.setInterleaved(False)
camRgb.setColorOrder(dai.ColorCameraProperties.ColorOrder.BGR)
camRgb.setFps(25)

# Network specific settings
detectionNetwork.setConfidenceThreshold(confidenceThreshold)
detectionNetwork.setNumClasses(classes)
detectionNetwork.setCoordinateSize(coordinates)
detectionNetwork.setAnchors(anchors)
detectionNetwork.setAnchorMasks(anchorMasks)
detectionNetwork.setIouThreshold(iouThreshold)
detectionNetwork.setBlobPath(nnPath)
detectionNetwork.setNumInferenceThreads(2)
detectionNetwork.input.setBlocking(False)

# Linking
camRgb.preview.link(detectionNetwork.input)
detectionNetwork.passthrough.link(xoutRgb.input)
detectionNetwork.out.link(nnOut.input)

# Coordinate conversion functions from ArUco detector
def image_to_center_coordinates(x, y, width, height):
    """
    Convert from image coordinates (top-left origin) to center coordinates.
    Center of frame becomes (0, 0), top-right is positive quadrant.
    """
    center_x = x - (width // 2)
    center_y = (height // 2) - y  # Flip Y axis so positive is upward
    return center_x, center_y

def center_to_image_coordinates(center_x, center_y, width, height):
    """
    Convert from center coordinates back to image coordinates for drawing.
    """
    x = center_x + (width // 2)
    y = (height // 2) - center_y  # Flip Y axis back
    return int(x), int(y)

def pixeltoM(coordinate):
    """
    Convert pixel coordinate to meters.
    Note: This now works with center-origin coordinates.
    """
    HFOV = 42.61  # degrees
    res_x = W  # Use the actual frame width
    groundWidth = 2 * survey_alt * math.tan(math.radians(HFOV / 2))
    cmpp = groundWidth * 100 / res_x
    return cmpp / 100 * coordinate

def get_target_id_from_label(label_text):
    """
    Map detection labels to target IDs
    Human: -1, Backpack: -2
    """
    label_lower = label_text.lower()
    if 'human' in label_lower:
        return -1, "human"
    elif 'backpack' in label_lower:
        return -2, "backpack"
    else:
        return None, label_text  # Unknown label

def process_target_detection(detection, frame_width, frame_height):
    """
    Process a YOLO detection and publish target information if appropriate
    """
    # Get bounding box center
    bbox_center_x = (detection.xmin + detection.xmax) / 2.0
    bbox_center_y = (detection.ymin + detection.ymax) / 2.0
    
    # Convert from normalized coordinates to pixel coordinates
    center_x_img = int(bbox_center_x * frame_width)
    center_y_img = int(bbox_center_y * frame_height)
    
    # Convert to center-origin coordinates
    center_x, center_y = image_to_center_coordinates(center_x_img, center_y_img, frame_width, frame_height)
    
    # Convert to meters
    center_x_m = pixeltoM(center_x)
    center_y_m = pixeltoM(center_y)
    
    # Get target ID and type
    # labels is a list, not a dict, so we need to access by index
    if detection.label < len(labels):
        label_text = labels[detection.label]
    else:
        label_text = f"class_{detection.label}"
    target_id, target_type = get_target_id_from_label(label_text)
    
    if target_id is None:
        return  # Skip unknown labels
    
    # Check if we should publish this detection
    
    # Log the detection
    rospy.loginfo(f"Target detected - Type: {target_type} | ID: {target_id} | "
                  f"Center (center-origin px): ({center_x},{center_y}) | "
                  f"Center (m): ({center_x_m:.3f},{center_y_m:.3f}) | "
                  f"Confidence: {detection.confidence:.2f}")

    
    # Create and publish transform
    time_found = rospy.Time.now()
    
    t = TransformStamped()
    t.header.stamp = time_found
    t.header.frame_id = camera_name
    t.child_frame_id = f"target_{target_type}"  # e.g., "target_human" or "target_backpack"

    # Use the center-origin coordinates in meters for the transform
    t.transform.translation.x = -center_x_m  # Negative because camera frame convention
    t.transform.translation.y = center_y_m   # Positive Y is upward in our system
    t.transform.translation.z = survey_alt - 0.15   # Distance from camera to target
    t.transform.rotation.x = 0.0
    t.transform.rotation.y = 0.0
    t.transform.rotation.z = 0.0
    t.transform.rotation.w = 1.0
    
    tfbr.sendTransform(t)
    
    # Create and publish target_msgs message
    target_msg = target_msgs()
    target_msg.header.stamp = time_found
    target_msg.header.frame_id = camera_name
    target_msg.target_id = target_id
    target_msg.target_type = target_type
    
    pub_found.publish(target_msg)
    
    rospy.loginfo(f"Published transform and target_found message for {target_type} (ID: {target_id})")

# Connect to device and start pipeline
with dai.Device(pipeline) as device:

    # Output queues will be used to get the rgb frames and nn data from the outputs defined above
    qRgb = device.getOutputQueue(name="rgb", maxSize=4, blocking=False)
    qDet = device.getOutputQueue(name="nn", maxSize=4, blocking=False)

    frame = None
    detections = []
    startTime = time.monotonic()
    counter = 0
    color2 = (255, 255, 255)

    # nn data, being the bounding box locations, are in <0..1> range - they need to be normalized with frame width/height
    def frameNorm(frame, bbox):
        normVals = np.full(len(bbox), frame.shape[0])
        normVals[::2] = frame.shape[1]
        return (np.clip(np.array(bbox), 0, 1) * normVals).astype(int)

    def processFrame(name, frame, detections):
        color = (255, 0, 0)
        annotated_frame = frame.copy()
        
        # Process each detection for target messaging
        frame_height, frame_width = frame.shape[:2]
        
        for detection in detections:
            bbox = frameNorm(annotated_frame, (detection.xmin, detection.ymin, detection.xmax, detection.ymax))
            
            # Get label text safely (labels is a list, not dict)
            if detection.label < len(labels):
                label_text = labels[detection.label]
            else:
                label_text = f"class_{detection.label}"
                
            cv2.putText(annotated_frame, label_text, (bbox[0] + 10, bbox[1] + 20), cv2.FONT_HERSHEY_DUPLEX, 0.5, 255)
            cv2.putText(annotated_frame, f"{int(detection.confidence * 100)}%", (bbox[0] + 10, bbox[1] + 40), cv2.FONT_HERSHEY_DUPLEX, 0.5, 255)
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
            
            # Process for target detection and publishing
            process_target_detection(detection, frame_width, frame_height)

        return annotated_frame

    # No cleanup needed for Human/Bag one-time detection

    while not rospy.is_shutdown():
        inRgb = qRgb.get()
        inDet = qDet.get()

        if inRgb is not None:
            frame = inRgb.getCvFrame()
            #cv2.putText(frame, "NN fps: {:.2f}".format(counter / (time.monotonic() - startTime)),
                        #(2, frame.shape[0] - 4), cv2.FONT_HERSHEY_TRIPLEX, 0.4, color2)

        if inDet is not None:
            detections = inDet.detections
            counter += 1

        if frame is not None:
            annotated_frame = processFrame("rgb", frame, detections)

            try:
                raw_ros_image = bridge.cv2_to_imgmsg(frame, "bgr8")
                raw_ros_image.header.stamp = rospy.Time.now()
                raw_ros_image.header.frame_id = "camera_frame"
                raw_image_pub.publish(raw_ros_image)
            	
            except Exception as e:
                rospy.logerr(f"Failed to publish raw image: {e}")
            
            try:
                ros_image = bridge.cv2_to_imgmsg(annotated_frame, "bgr8")
                ros_image.header.stamp = rospy.Time.now()
                ros_image.header.frame_id = "camera_frame"
                image_pub.publish(ros_image)

            except Exception as e:
                rospy.logerr(f"Failed to publish image: {e}")

        if cv2.waitKey(1) == ord('q'):
            break
