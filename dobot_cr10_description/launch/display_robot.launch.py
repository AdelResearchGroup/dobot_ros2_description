"""Show the CR10 in RViz with joint sliders.

Usage:
    ros2 launch dobot_cr10_description display_robot.launch.py
    ros2 launch dobot_cr10_description display_robot.launch.py prefix:=arm_ use_rviz:=false
"""

from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution


def generate_launch_description():
    pkg_share = FindPackageShare("dobot_cr10_description")
    use_rviz = LaunchConfiguration("use_rviz")

    robot_description = ParameterValue(
        Command(
            [
                "xacro ",
                PathJoinSubstitution([pkg_share, "urdf", "cr10_robot.urdf.xacro"]),
                " prefix:=",
                LaunchConfiguration("prefix"),
            ]
        ),
        value_type=str,
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument("use_rviz", default_value="true", description="Launch RViz and joint sliders"),
            DeclareLaunchArgument("prefix", default_value="", description="Prefix for link and joint names"),
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                name="robot_state_publisher",
                output="screen",
                parameters=[{"robot_description": robot_description}],
            ),
            Node(
                package="joint_state_publisher_gui",
                executable="joint_state_publisher_gui",
                name="joint_state_publisher_gui",
                condition=IfCondition(use_rviz),
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                name="rviz2",
                output="screen",
                arguments=["-d", PathJoinSubstitution([pkg_share, "rviz", "robot_visualization.rviz"])],
                condition=IfCondition(use_rviz),
            ),
        ]
    )
