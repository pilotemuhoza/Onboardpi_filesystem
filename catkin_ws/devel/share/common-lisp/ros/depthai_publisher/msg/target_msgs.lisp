; Auto-generated. Do not edit!


(cl:in-package depthai_publisher-msg)


;//! \htmlinclude target_msgs.msg.html

(cl:defclass <target_msgs> (roslisp-msg-protocol:ros-message)
  ((header
    :reader header
    :initarg :header
    :type std_msgs-msg:Header
    :initform (cl:make-instance 'std_msgs-msg:Header))
   (target_id
    :reader target_id
    :initarg :target_id
    :type cl:integer
    :initform 0)
   (target_type
    :reader target_type
    :initarg :target_type
    :type cl:string
    :initform ""))
)

(cl:defclass target_msgs (<target_msgs>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <target_msgs>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'target_msgs)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name depthai_publisher-msg:<target_msgs> is deprecated: use depthai_publisher-msg:target_msgs instead.")))

(cl:ensure-generic-function 'header-val :lambda-list '(m))
(cl:defmethod header-val ((m <target_msgs>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader depthai_publisher-msg:header-val is deprecated.  Use depthai_publisher-msg:header instead.")
  (header m))

(cl:ensure-generic-function 'target_id-val :lambda-list '(m))
(cl:defmethod target_id-val ((m <target_msgs>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader depthai_publisher-msg:target_id-val is deprecated.  Use depthai_publisher-msg:target_id instead.")
  (target_id m))

(cl:ensure-generic-function 'target_type-val :lambda-list '(m))
(cl:defmethod target_type-val ((m <target_msgs>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader depthai_publisher-msg:target_type-val is deprecated.  Use depthai_publisher-msg:target_type instead.")
  (target_type m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <target_msgs>) ostream)
  "Serializes a message object of type '<target_msgs>"
  (roslisp-msg-protocol:serialize (cl:slot-value msg 'header) ostream)
  (cl:let* ((signed (cl:slot-value msg 'target_id)) (unsigned (cl:if (cl:< signed 0) (cl:+ signed 4294967296) signed)))
    (cl:write-byte (cl:ldb (cl:byte 8 0) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) unsigned) ostream)
    )
  (cl:let ((__ros_str_len (cl:length (cl:slot-value msg 'target_type))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_str_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_str_len) ostream))
  (cl:map cl:nil #'(cl:lambda (c) (cl:write-byte (cl:char-code c) ostream)) (cl:slot-value msg 'target_type))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <target_msgs>) istream)
  "Deserializes a message object of type '<target_msgs>"
  (roslisp-msg-protocol:deserialize (cl:slot-value msg 'header) istream)
    (cl:let ((unsigned 0))
      (cl:setf (cl:ldb (cl:byte 8 0) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) unsigned) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'target_id) (cl:if (cl:< unsigned 2147483648) unsigned (cl:- unsigned 4294967296))))
    (cl:let ((__ros_str_len 0))
      (cl:setf (cl:ldb (cl:byte 8 0) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) __ros_str_len) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'target_type) (cl:make-string __ros_str_len))
      (cl:dotimes (__ros_str_idx __ros_str_len msg)
        (cl:setf (cl:char (cl:slot-value msg 'target_type) __ros_str_idx) (cl:code-char (cl:read-byte istream)))))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<target_msgs>)))
  "Returns string type for a message object of type '<target_msgs>"
  "depthai_publisher/target_msgs")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'target_msgs)))
  "Returns string type for a message object of type 'target_msgs"
  "depthai_publisher/target_msgs")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<target_msgs>)))
  "Returns md5sum for a message object of type '<target_msgs>"
  "cf2e37e21ec3caab851fb7df883d9cb9")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'target_msgs)))
  "Returns md5sum for a message object of type 'target_msgs"
  "cf2e37e21ec3caab851fb7df883d9cb9")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<target_msgs>)))
  "Returns full string definition for message of type '<target_msgs>"
  (cl:format cl:nil "# TargetFound.msg~%# Simple message for ArUco target detection events~%~%# Header with timestamp~%Header header~%~%# Target identification~%int32 target_id              # ArUco marker ID~%string target_type           # Type of target (e.g., \"aruco\", \"qr\", \"landmark\")~%================================================================================~%MSG: std_msgs/Header~%# Standard metadata for higher-level stamped data types.~%# This is generally used to communicate timestamped data ~%# in a particular coordinate frame.~%# ~%# sequence ID: consecutively increasing ID ~%uint32 seq~%#Two-integer timestamp that is expressed as:~%# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')~%# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')~%# time-handling sugar is provided by the client library~%time stamp~%#Frame this data is associated with~%string frame_id~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'target_msgs)))
  "Returns full string definition for message of type 'target_msgs"
  (cl:format cl:nil "# TargetFound.msg~%# Simple message for ArUco target detection events~%~%# Header with timestamp~%Header header~%~%# Target identification~%int32 target_id              # ArUco marker ID~%string target_type           # Type of target (e.g., \"aruco\", \"qr\", \"landmark\")~%================================================================================~%MSG: std_msgs/Header~%# Standard metadata for higher-level stamped data types.~%# This is generally used to communicate timestamped data ~%# in a particular coordinate frame.~%# ~%# sequence ID: consecutively increasing ID ~%uint32 seq~%#Two-integer timestamp that is expressed as:~%# * stamp.sec: seconds (stamp_secs) since epoch (in Python the variable is called 'secs')~%# * stamp.nsec: nanoseconds since stamp_secs (in Python the variable is called 'nsecs')~%# time-handling sugar is provided by the client library~%time stamp~%#Frame this data is associated with~%string frame_id~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <target_msgs>))
  (cl:+ 0
     (roslisp-msg-protocol:serialization-length (cl:slot-value msg 'header))
     4
     4 (cl:length (cl:slot-value msg 'target_type))
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <target_msgs>))
  "Converts a ROS message object to a list"
  (cl:list 'target_msgs
    (cl:cons ':header (header msg))
    (cl:cons ':target_id (target_id msg))
    (cl:cons ':target_type (target_type msg))
))
