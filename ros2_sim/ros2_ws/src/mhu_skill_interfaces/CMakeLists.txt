cmake_minimum_required(VERSION 3.8)
project(mhu_skill_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "action/TapElement.action"
  "action/PressHardKey.action"
  "srv/FindElement.srv"
  "srv/TapTarget.srv"
  "srv/PressKey.srv"
  "srv/GetSnapshot.srv"
  "srv/TriggerWarning.srv"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
