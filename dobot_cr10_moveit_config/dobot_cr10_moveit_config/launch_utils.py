"""Launch arguments shared by this package's launch files, and building the MoveIt config from them."""

from __future__ import annotations

from launch.actions import DeclareLaunchArgument
from launch.launch_context import LaunchContext
from launch.substitutions import LaunchConfiguration
from moveit_configs_utils import MoveItConfigs

from dobot_cr10_moveit_config.builder import DEFAULT_CONTROLLER_NAME, build_moveit_config


def declare_moveit_config_args() -> list[DeclareLaunchArgument]:
    return [
        DeclareLaunchArgument("prefix", default_value="", description="Prefix of the arm's link and joint names"),
        DeclareLaunchArgument(
            "controller_name",
            default_value=DEFAULT_CONTROLLER_NAME,
            description="FollowJointTrajectory controller MoveIt sends trajectories to (the driver's node name)",
        ),
        DeclareLaunchArgument(
            "robot_description_file",
            default_value="",
            description="Xacro of the whole robot (absolute path); empty for the standalone arm",
        ),
        DeclareLaunchArgument(
            "virtual_joint_parent",
            default_value="world",
            description="Frame the URDF root is fixed to in MoveIt; empty for no virtual joint",
        ),
    ]


def moveit_config_from_context(context: LaunchContext) -> MoveItConfigs:
    def arg(name: str) -> str:
        return LaunchConfiguration(name).perform(context)

    return build_moveit_config(
        prefix=arg("prefix"),
        controller_name=arg("controller_name"),
        robot_description_file=arg("robot_description_file") or None,
        virtual_joint_parent=arg("virtual_joint_parent") or None,
    )
