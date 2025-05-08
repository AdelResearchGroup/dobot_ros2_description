from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            Node(
                package="dobot_tcp_controller",
                executable="dobot_tcp",
                name="dobot_controller",
                output="screen",
                parameters=[],
            )
        ]
    )
