#!/usr/bin/env python3
"""
YOLO detection code refactored to follow the ArUco detector pattern
Subscribes to /depthai_node/image/compressed and publishes detections
"""

from pathlib import Path
import cv2
import depthai as dai
import numpy as np
import time
import argparse
import json
import blobconverter

import rospy
from sensor_msgs.msg import CompressedImage
from cv_bridge import CvBridge, CvBridgeError

class YOLODetector:
    frame_sub_topic = '/depthai_node/image/compressed'
    
    def __init__(self):
        # Parse arguments
        parser = argparse.ArgumentParser()
        parser.add_argument("-m", "--model", help="Provide model name or model path for inference",
                            default='model2/best_openvino_2022.1_6shave.blob', type=str)
        parser.add_argument("-c", "--config", help="Provide config path for inference",
                            default='model2/best.json', type=str)
        args = parser.parse_args()
        
        # Publisher for detection results
        self.detection_pub = rospy.Publisher('/yolo_detections/image/compressed', CompressedImage, queue_size=10)
        self.br = CvBridge()
        
        # Load model configuration
        self.load_config(args.config)
        
        # Initialize DepthAI pipeline
        self.setup_pipeline(args.model)
        
        # Performance tracking
        self.startTime = time.monotonic()
        self.counter = 0
        
        # Subscribe to image topic
        if not rospy.is_shutdown():
            self.frame_sub = rospy.Subscriber(
                self.frame_sub_topic, CompressedImage, self.img_callback)
                
        rospy.loginfo("Subscribed to {}".format(self.frame_sub_topic))
        rospy.loginfo("Publishing detections to /yolo_detections/image/compressed")

    def load_config(self, config_path):
        """Load model configuration from JSON file"""
        configPath = Path(config_path)
        if not configPath.exists():
            raise ValueError("Path {} does not exist!".format(configPath))

        with configPath.open() as f:
            config = json.load(f)
        
        nnConfig = config.get("nn_config", {})

        # Parse input shape
        if "input_size" in nnConfig:
            self.W, self.H = tuple(map(int, nnConfig.get("input_size").split('x')))

        # Extract metadata
        metadata = nnConfig.get("NN_specific_metadata", {})
        self.classes = metadata.get("classes", {})
        self.coordinates = metadata.get("coordinates", {})
        self.anchors = metadata.get("anchors", {})
        self.anchorMasks = metadata.get("anchor_masks", {})
        self.iouThreshold = metadata.get("iou_threshold", {})
        self.confidenceThreshold = metadata.get("confidence_threshold", {})

        print("Model metadata:", metadata)

        # Parse labels
        nnMappings = config.get("mappings", {})
        self.labels = nnMappings.get("labels", {})
        print("Labels:", self.labels)

    def setup_pipeline(self, model_path):
        """Setup DepthAI pipeline for neural network inference"""
        # Get model path
        nnPath = model_path
        if not Path(nnPath).exists():
            print("No blob found at {}. Looking into DepthAI model zoo.".format(nnPath))
            nnPath = str(blobconverter.from_zoo(model_path, shaves=6, zoo_type="depthai", use_cache=True))

        # Create pipeline
        self.pipeline = dai.Pipeline()

        # Define neural network node
        self.detectionNetwork = self.pipeline.create(dai.node.YoloDetectionNetwork)
        self.nnIn = self.pipeline.create(dai.node.XLinkIn)
        self.nnOut = self.pipeline.create(dai.node.XLinkOut)

        self.nnIn.setStreamName("nnIn")
        self.nnOut.setStreamName("nn")

        # Network specific settings
        self.detectionNetwork.setConfidenceThreshold(self.confidenceThreshold)
        self.detectionNetwork.setNumClasses(self.classes)
        self.detectionNetwork.setCoordinateSize(self.coordinates)
        self.detectionNetwork.setAnchors(self.anchors)
        self.detectionNetwork.setAnchorMasks(self.anchorMasks)
        self.detectionNetwork.setIouThreshold(self.iouThreshold)
        self.detectionNetwork.setBlobPath(nnPath)
        self.detectionNetwork.setNumInferenceThreads(2)
        self.detectionNetwork.input.setBlocking(False)

        # Linking
        self.nnIn.out.link(self.detectionNetwork.input)
        self.detectionNetwork.out.link(self.nnOut.input)

        # Connect to device and start pipeline
        self.device = dai.Device(self.pipeline)
        
        # Input and output queues
        self.qIn = self.device.getInputQueue(name="nnIn", maxSize=4, blocking=False)
        self.qDet = self.device.getOutputQueue(name="nn", maxSize=4, blocking=False)
        
        rospy.loginfo("DepthAI pipeline initialized successfully")

    def img_callback(self, msg_in):
        """Image callback function"""
        try:
            frame = self.br.compressed_imgmsg_to_cv2(msg_in)
        except CvBridgeError as e:
            rospy.logerr(e)
            return
        
        # Run YOLO detection
        detected_frame = self.detect_targets(frame)
        
        # Publish result
        self.publish_to_ros(detected_frame)

    def detect_targets(self, frame):
        """Run YOLO detection on frame"""
        # Resize frame to model input size
        resized_frame = cv2.resize(frame, (self.W, self.H))
        
        # Create DepthAI ImgFrame
        img = dai.ImgFrame()
        img.setData(resized_frame.transpose(2, 0, 1).flatten())
        img.setTimestamp(time.monotonic())
        img.setWidth(self.W)
        img.setHeight(self.H)
        img.setType(dai.ImgFrame.Type.BGR888p)
        
        # Send frame to neural network
        self.qIn.send(img)
        
        # Wait a bit for processing
        time.sleep(0.01)
        
        # Get detection results
        detections = []
        inDet = self.qDet.tryGet()
        if inDet is not None:
            detections = inDet.detections
            self.counter += 1

        # Process frame with detections
        return self.process_frame(frame, detections)

    def frameNorm(self, frame, bbox):
        """Normalize bounding box coordinates to frame dimensions"""
        normVals = np.full(len(bbox), frame.shape[0])
        normVals[::2] = frame.shape[1]
        return (np.clip(np.array(bbox), 0, 1) * normVals).astype(int)

    def process_frame(self, frame, detections):
        """Process frame with detection annotations"""
        color = (0, 255, 0)  # Green color for bounding boxes
        annotated_frame = frame.copy()
        
        detection_count = 0
        for detection in detections:
            bbox = self.frameNorm(annotated_frame, (detection.xmin, detection.ymin, detection.xmax, detection.ymax))
            
            # Get label text
            label_text = self.labels.get(detection.label, f"Class {detection.label}")
            confidence_text = f"{int(detection.confidence * 100)}%"
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
            
            # Draw label and confidence
            cv2.putText(annotated_frame, label_text, (bbox[0] + 10, bbox[1] + 20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            cv2.putText(annotated_frame, confidence_text, (bbox[0] + 10, bbox[1] + 45), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            # Log detections for human and backpack
            if label_text.lower() in ['human', 'person', 'backpack']:
                rospy.loginfo("Target detected - {}: {:.2f}%".format(label_text, detection.confidence * 100))
                detection_count += 1

        # Add FPS counter
        if (time.monotonic() - self.startTime) > 0:
            fps = self.counter / (time.monotonic() - self.startTime)
            cv2.putText(annotated_frame, f"FPS: {fps:.1f}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        # Add detection count
        cv2.putText(annotated_frame, f"Targets: {detection_count}", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        return annotated_frame

    def publish_to_ros(self, frame):
        """Publish processed frame to ROS topic"""
        msg_out = CompressedImage()
        msg_out.header.stamp = rospy.Time.now()
        msg_out.format = "jpeg"
        msg_out.data = np.array(cv2.imencode('.jpg', frame)[1]).tostring()
        self.detection_pub.publish(msg_out)

def main():
    rospy.init_node('yolo_target_detector', anonymous=True)
    rospy.loginfo("Starting YOLO target detection...")
    
    try:
        yolo_detector = YOLODetector()
        rospy.spin()
    except Exception as e:
        rospy.logerr(f"Error starting YOLO detector: {e}")

if __name__ == '__main__':
    main()
