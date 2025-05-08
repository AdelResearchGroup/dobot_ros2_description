import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    # Get the package directory
    pkg_name = "dobot_cr10_description"
    urdf_relative_path = "urdf/cr10_robot.urdf"
    urdf_path = os.path.join(get_package_share_directory(pkg_name), urdf_relative_path)

    # RViz configuration file
    rviz_config_file = os.path.join(get_package_share_directory(pkg_name), "rviz", "robot_visualization.rviz")

    # Declare launch argument
    use_rviz = LaunchConfiguration("use_rviz")

    return LaunchDescription(
        [
            DeclareLaunchArgument("use_rviz", default_value="true", description="Launch RViz"),
            # Robot State Publisher
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                name="robot_state_publisher",
                output="screen",
                parameters=[{"robot_description": open(urdf_path).read()}],
            ),
            # Joint State Publisher GUI (only launch if use_rviz is true)
            Node(
                package="joint_state_publisher_gui",
                executable="joint_state_publisher_gui",
                name="joint_state_publisher_gui",
                condition=IfCondition(use_rviz),
            ),
            # RViz for visualization (only launch if use_rviz is true)
            Node(
                package="rviz2",
                executable="rviz2",
                name="rviz2",
                output="screen",
                arguments=["-d", rviz_config_file],
                condition=IfCondition(use_rviz),
            ),
        ]
    )
