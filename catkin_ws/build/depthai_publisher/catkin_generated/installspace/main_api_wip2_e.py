#!/usr/bin/env python3
"""
Emulated target generator that creates random human/bag detections
Simplified version that only transmits target information
"""

import rospy
import tf2_ros
from geometry_msgs.msg import TransformStamped
import math
import random
import time

# Import your custom message
from depthai_publisher.msg import target_msgs

# Constants for coordinate system
camera_name = "camera"
survey_alt = rospy.get_param('surveyAlt', 1.5)

class EmulatedTargetGenerator:
    def __init__(self):
        # Publishers for target detection
        self.tfbr = tf2_ros.TransformBroadcaster()
        self.pub_found = rospy.Publisher('/emulated_uav/target_found', target_msgs, queue_size=10)
        
        rospy.loginfo("Starting emulated target generator")
        
        # EMULATION VARIABLES - control fake detection generation
        self.target_types = ['human', 'bag']  # Two types we can detect
        # Randomize the order of targets
        random.shuffle(self.target_types)
        rospy.loginfo(f"Detection order will be: {self.target_types[0]} first, then {self.target_types[1]}")
        
        self.generated_count = 0  # How many detections we've made
        self.max_detections = 2  # Generate 1 human and 1 bag
        self.last_generation_time = time.time()
        self.generation_interval = 60.0  # 60 seconds between detections
        
        # Frame dimensions for coordinate calculations
        self.frame_width = 416
        self.frame_height = 416
        
        # Start emulation timer
        rospy.loginfo("Starting emulated target generation timer...")
        self.timer = rospy.Timer(rospy.Duration(0.1), self.emulated_timer_callback)  # 10 Hz rate

    def emulated_timer_callback(self, event):
        """
        Timer that generates target detections at random intervals.
        """
        current_time = time.time()
        
        # Check if enough time has passed AND we haven't generated all detections yet
        if (self.generated_count < self.max_detections and 
            current_time - self.last_generation_time >= self.generation_interval):
            
            # Select target type in order: first human, then bag
            target_type = self.target_types[self.generated_count]
            
            # Process this "detection" through the normal pipeline
            self.process_emulated_detection(target_type)
            
            # Update tracking variables for next detection
            self.generated_count += 1
            self.last_generation_time = current_time
            
            rospy.loginfo(f"Generated emulated {target_type} detection ({self.generated_count}/{self.max_detections})")

    def process_emulated_detection(self, target_type):
        """
        Process a single emulated target detection.
        Creates random center position and publishes target information.
        """
        # Generate random center position
        margin_px = 80  # Keep detection away from edges
        center_x_img = random.randint(margin_px, self.frame_width - margin_px)
        center_y_img = random.randint(margin_px, self.frame_height - margin_px)
        
        # Convert to center-origin coordinates
        center_x, center_y = self.image_to_center_coordinates(center_x_img, center_y_img, self.frame_width, self.frame_height)
        
        # Convert to meters
        center_x_m = self.pixeltoM(center_x)
        center_y_m = self.pixeltoM(center_y)
        
        # Get target ID based on type
        target_id, target_type_clean = self.get_target_id_from_label(target_type)
        
        # Log the detection
        rospy.loginfo(f"Target detected - Type: {target_type_clean} | ID: {target_id} | "
                      f"Center (center-origin px): ({center_x},{center_y}) | "
                      f"Center (m): ({center_x_m:.3f},{center_y_m:.3f})")
        
        # Create and publish transform
        time_found = rospy.Time.now()
        
        t = TransformStamped()
        t.header.stamp = time_found
        t.header.frame_id = camera_name
        t.child_frame_id = f"target_{target_type_clean}"  # e.g., "target_human" or "target_bag"

        # Use the center-origin coordinates in meters for the transform
        t.transform.translation.x = -center_x_m  # Negative because camera frame convention
        t.transform.translation.y = center_y_m   # Positive Y is upward in our system
        t.transform.translation.z = survey_alt - 0.15   # Distance from camera to target
        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = 0.0
        t.transform.rotation.w = 1.0
        self.tfbr.sendTransform(t)
        
        # Create and publish target_msgs message
        target_msg = target_msgs()
        target_msg.header.stamp = time_found
        target_msg.header.frame_id = camera_name
        target_msg.target_id = target_id
        target_msg.target_type = target_type_clean
        
        self.pub_found.publish(target_msg)
        
        rospy.loginfo(f"Published transform and target_found message for {target_type_clean} (ID: {target_id})")

    def image_to_center_coordinates(self, x, y, width, height):
        """
        Convert from image coordinates (top-left origin) to center coordinates.
        Center of frame becomes (0, 0), top-right is positive quadrant.
        """
        center_x = x - (width // 2)
        center_y = (height // 2) - y  # Flip Y axis so positive is upward
        return center_x, center_y

    def pixeltoM(self, coordinate):
        """
        Convert pixel coordinate to meters.
        """
        HFOV = 42.61  # degrees
        res_x = self.frame_width  # Use the actual frame width
        survey_alt = rospy.get_param('surveyAlt', 1.85)
        groundWidth = 2 * survey_alt * math.tan(math.radians(HFOV / 2))
        cmpp = groundWidth * 100 / res_x
        return cmpp / 100 * coordinate

    def get_target_id_from_label(self, label_text):
        """
        Map detection labels to target IDs
        Human: -1, Bag: -2
        """
        label_lower = label_text.lower()
        if 'human' in label_lower or 'person' in label_lower:
            return -1, "human"
        elif 'bag' in label_lower:
            return -2, "bag"
        else:
            return None, label_text  # Unknown label

def main():
    """
    Main function that starts the ROS node and begins processing.
    """
    rospy.init_node('emulated_target_generator', anonymous=True)
    rospy.loginfo("Starting emulated target generator...")
    
    generator = EmulatedTargetGenerator()
    
    try:
        rospy.spin()  # Keep the program running
    except KeyboardInterrupt:
        rospy.loginfo("Shutting down emulated target generator")

if __name__ == '__main__':
    main()