cmake_minimum_required(VERSION 3.22)
project(dobot_cr10_moveit_config)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

# Python helpers shared by the launch files (and by bringups): build_moveit_config, ros2_controllers_params
ament_python_install_package(${PROJECT_NAME})

ament_package()

install(
  DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  PATTERN "setup_assistant.launch" EXCLUDE)
install(DIRECTORY config DESTINATION share/${PROJECT_NAME})
install(FILES .setup_assistant DESTINATION share/${PROJECT_NAME})
