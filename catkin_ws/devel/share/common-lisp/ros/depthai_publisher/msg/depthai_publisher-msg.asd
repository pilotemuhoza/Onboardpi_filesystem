
(cl:in-package :asdf)

(defsystem "depthai_publisher-msg"
  :depends-on (:roslisp-msg-protocol :roslisp-utils :std_msgs-msg
)
  :components ((:file "_package")
    (:file "target_msgs" :depends-on ("_package_target_msgs"))
    (:file "_package_target_msgs" :depends-on ("_package"))
  ))