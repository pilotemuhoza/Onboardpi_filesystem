cmake_minimum_required(VERSION 3.0.2)
project(depthai_publisher)

## Find catkin macros and libraries
find_package(catkin REQUIRED COMPONENTS
  roscpp
  rospy
  std_msgs
  message_generation  # Add this for custom messages
)

## Uncomment this if the package has a setup.py
catkin_python_setup()

################################################
## Declare ROS messages, services and actions ##
################################################

## Generate messages in the 'msg' folder
add_message_files(
  FILES
  target_msgs.msg  # Add your custom message file here
)

## Generate added messages and services with any dependencies listed here
generate_messages(
  DEPENDENCIES
  std_msgs  # List dependencies for your messages
)

###################################
## catkin specific configuration ##
###################################

catkin_package(
#  INCLUDE_DIRS include
#  LIBRARIES depthai_publisher
  CATKIN_DEPENDS roscpp rospy std_msgs message_runtime  # Add message_runtime
#  DEPENDS system_lib
)

###########
## Build ##
###########

## Specify additional locations of header files
include_directories(
# include
  ${catkin_INCLUDE_DIRS}
)

#############
## Install ##
#############

## Mark executable scripts (Python etc.) for installation
catkin_install_python(PROGRAMS
  scripts/dai_publisher 
  scripts/aruco_subscriber
  scripts/aruco_subscriber_e
  src/YOLO_deployment/main_api_wip2.py
  src/YOLO_deployment/main_api_wip2_e.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

#############
## Testing ##
#############
