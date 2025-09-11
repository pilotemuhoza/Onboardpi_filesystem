;; Auto-generated. Do not edit!


(when (boundp 'depthai_publisher::target_msgs)
  (if (not (find-package "DEPTHAI_PUBLISHER"))
    (make-package "DEPTHAI_PUBLISHER"))
  (shadow 'target_msgs (find-package "DEPTHAI_PUBLISHER")))
(unless (find-package "DEPTHAI_PUBLISHER::TARGET_MSGS")
  (make-package "DEPTHAI_PUBLISHER::TARGET_MSGS"))

(in-package "ROS")
;;//! \htmlinclude target_msgs.msg.html
(if (not (find-package "STD_MSGS"))
  (ros::roseus-add-msgs "std_msgs"))


(defclass depthai_publisher::target_msgs
  :super ros::object
  :slots (_header _target_id _target_type ))

(defmethod depthai_publisher::target_msgs
  (:init
   (&key
    ((:header __header) (instance std_msgs::Header :init))
    ((:target_id __target_id) 0)
    ((:target_type __target_type) "")
    )
   (send-super :init)
   (setq _header __header)
   (setq _target_id (round __target_id))
   (setq _target_type (string __target_type))
   self)
  (:header
   (&rest __header)
   (if (keywordp (car __header))
       (send* _header __header)
     (progn
       (if __header (setq _header (car __header)))
       _header)))
  (:target_id
   (&optional __target_id)
   (if __target_id (setq _target_id __target_id)) _target_id)
  (:target_type
   (&optional __target_type)
   (if __target_type (setq _target_type __target_type)) _target_type)
  (:serialization-length
   ()
   (+
    ;; std_msgs/Header _header
    (send _header :serialization-length)
    ;; int32 _target_id
    4
    ;; string _target_type
    4 (length _target_type)
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; std_msgs/Header _header
       (send _header :serialize s)
     ;; int32 _target_id
       (write-long _target_id s)
     ;; string _target_type
       (write-long (length _target_type) s) (princ _target_type s)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; std_msgs/Header _header
     (send _header :deserialize buf ptr-) (incf ptr- (send _header :serialization-length))
   ;; int32 _target_id
     (setq _target_id (sys::peek buf ptr- :integer)) (incf ptr- 4)
   ;; string _target_type
     (let (n) (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4) (setq _target_type (subseq buf ptr- (+ ptr- n))) (incf ptr- n))
   ;;
   self)
  )

(setf (get depthai_publisher::target_msgs :md5sum-) "cf2e37e21ec3caab851fb7df883d9cb9")
(setf (get depthai_publisher::target_msgs :datatype-) "depthai_publisher/target_msgs")
(setf (get depthai_publisher::target_msgs :definition-)
      "# TargetFound.msg
# Simple message for ArUco target detection events

# Header with timestamp
Header header

# Target identification
int32 target_id              # ArUco marker ID
string target_type           # Type of target (e.g., \"aruco\", \"qr\", \"landmark\")
================================================================================
MSG: std_msgs/Header
# Standard metadata for higher-level stamped data types.
# This is generally used to communicate timestamped data 
# in a particular coordinate frame.
# 
# sequence ID: consecutively increasing ID 
uint32 seq
#Two-integer timestamp that is expressed as:
# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')
# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')
# time-handling sugar is provided by the client library
time stamp
#Frame this data is associated with
string frame_id

")



(provide :depthai_publisher/target_msgs "cf2e37e21ec3caab851fb7df883d9cb9")


