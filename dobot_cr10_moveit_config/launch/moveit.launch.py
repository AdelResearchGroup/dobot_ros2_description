"""Start everything MoveIt needs for the CR10: robot_state_publisher, move_group, the virtual joint TF and,
optionally, RViz and mock hardware. This is the launch file to include from a bringup.

Usage:
    ros2 launch dobot_cr10_moveit_config moveit.launch.py                          # real arm (start the driver)
    ros2 launch dobot_cr10_moveit_config moveit.launch.py use_mock_hardware:=true use_rviz:=true
    ros2 launch dobot_cr10_moveit_config moveit.launch.py prefix:=arm_ virtual_joint_parent:= \
        robot_description_file:=/path/to/whole_robot.urdf.xacro namespace:=bunker

With use_mock_hardware:=false, MoveIt sends trajectories to <controller_name>/follow_joint_trajectory, which the
dobot_tcp_controller node serves (its node name must equal controller_name). With use_mock_hardware:=true, a
ros2_control mock system and a JointTrajectoryController named <controller_name> take its place.
"""

import tempfile

import yaml
from launch_ros.actions import Node, PushROSNamespace
from moveit_configs_utils.launches import (
    generate_move_group_launch,
    generate_moveit_rviz_launch,
    generate_rsp_launch,
    generate_static_virtual_joint_tfs_launch,
)

from dobot_cr10_moveit_config import ros2_controllers_params
from dobot_cr10_moveit_config.launch_utils import declare_moveit_config_args, moveit_config_from_context
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, OpaqueFunction
from launch.substitutions import LaunchConfiguration


def _flag(context, name: str) -> bool:
    return LaunchConfiguration(name).perform(context).lower() in ("true", "1", "yes")


def _setup(context):
    moveit_config = moveit_config_from_context(context)
    entities = [generate_rsp_launch(moveit_config), generate_move_group_launch(moveit_config)]

    if LaunchConfiguration("virtual_joint_parent").perform(context):
        entities.append(generate_static_virtual_joint_tfs_launch(moveit_config))
    if _flag(context, "use_rviz"):
        entities.append(generate_moveit_rviz_launch(moveit_config))
    if _flag(context, "use_mock_hardware"):
        entities += _mock_hardware(context)
    return entities


def _mock_hardware(context):
    prefix = LaunchConfiguration("prefix").perform(context)
    controller_name = LaunchConfiguration("controller_name").perform(context)
    with tempfile.NamedTemporaryFile("w", prefix="cr10_ros2_controllers_", suffix=".yaml", delete=False) as f:
        yaml.safe_dump(ros2_controllers_params(prefix, controller_name), f)

    return [
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            parameters=[f.name],
            # The controller manager reads the URDF from robot_state_publisher's topic in the same namespace.
            remappings=[("~/robot_description", "robot_description")],
            output="screen",
        ),
        *[
            Node(
                package="controller_manager",
                executable="spawner",
                arguments=[name, "--controller-manager", "controller_manager"],
                output="screen",
            )
            for name in (controller_name, "joint_state_broadcaster")
        ],
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            *declare_moveit_config_args(),
            DeclareLaunchArgument("namespace", default_value="", description="Namespace for all nodes"),
            DeclareLaunchArgument("use_rviz", default_value="false", description="Start RViz"),
            DeclareLaunchArgument(
                "use_mock_hardware", default_value="false", description="Simulate the arm with ros2_control"
            ),
            GroupAction([PushROSNamespace(LaunchConfiguration("namespace")), OpaqueFunction(function=_setup)]),
        ]
    )
