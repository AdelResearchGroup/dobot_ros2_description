"""Start static TFs for the SRDF virtual joints for the CR10. See dobot_cr10_moveit_config/launch_utils.py for the arguments."""

from launch import LaunchDescription
from launch.actions import OpaqueFunction
from moveit_configs_utils.launches import generate_static_virtual_joint_tfs_launch

from dobot_cr10_moveit_config.launch_utils import declare_moveit_config_args, moveit_config_from_context


def generate_launch_description():
    return LaunchDescription(
        [
            *declare_moveit_config_args(),
            OpaqueFunction(function=lambda context: [generate_static_virtual_joint_tfs_launch(moveit_config_from_context(context))]),
        ]
    )
