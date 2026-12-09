"""Standalone CR10 without a prefix (uses config/ros2_controllers.yaml as is). For a prefix, a namespace or a
mounted arm, use moveit.launch.py use_mock_hardware:=true."""

from moveit_configs_utils.launches import generate_spawn_controllers_launch

from dobot_cr10_moveit_config import build_moveit_config


def generate_launch_description():
    return generate_spawn_controllers_launch(build_moveit_config())
