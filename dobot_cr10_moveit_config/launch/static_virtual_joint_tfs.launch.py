from moveit_configs_utils import MoveItConfigsBuilder
from moveit_configs_utils.launches import generate_static_virtual_joint_tfs_launch


def generate_launch_description():
    moveit_config = (
        MoveItConfigsBuilder("cr10_robot", package_name="dobot_cr10_moveit_config")
        .planning_pipelines(pipelines=["ompl", "pilz_industrial_motion_planner", "stomp"])
        .to_moveit_configs()
    )
    return generate_static_virtual_joint_tfs_launch(moveit_config)
