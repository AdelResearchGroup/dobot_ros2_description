"""Build the CR10 MoveIt configuration in one place, for every launch file of this package and for bringups.

The SRDF and YAML files in config/ stay in the format MoveIt Setup Assistant writes, with unprefixed joint and
link names and the controller named DEFAULT_CONTROLLER_NAME. The prefix and controller name are applied here, so
the files can still be edited with the Setup Assistant.
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from moveit_configs_utils import MoveItConfigs, MoveItConfigsBuilder

PACKAGE = "dobot_cr10_moveit_config"
ROBOT_NAME = "cr10_robot"
PLANNING_PIPELINES = ["ompl", "pilz_industrial_motion_planner", "stomp"]
# Name of the trajectory controller in config/moveit_controllers.yaml and config/ros2_controllers.yaml. It matches
# the default node name of dobot_tcp_controller, which serves dobot_controller/follow_joint_trajectory.
DEFAULT_CONTROLLER_NAME = "dobot_controller"
JOINTS = [f"joint{i}" for i in range(1, 7)]


def build_moveit_config(
    prefix: str = "",
    controller_name: str = DEFAULT_CONTROLLER_NAME,
    robot_description_file: str | None = None,
    virtual_joint_parent: str | None = "world",
) -> MoveItConfigs:
    """Return the MoveIt configuration of the CR10.

    Args:
        prefix: prepended to the arm's link and joint names; must match the URDF and the driver's joint_prefix.
        controller_name: name of the FollowJointTrajectory controller (the driver's node name, or the
            ros2_control controller with mock hardware).
        robot_description_file: xacro of the whole robot, absolute or relative to this package. The default is
            the standalone arm. It is given the xacro argument prefix.
        virtual_joint_parent: frame the SRDF's virtual joint attaches the URDF root to, or None/"" for no
            virtual joint (e.g. when the arm is mounted on a mobile base and the base is the planning frame).
    """
    builder = (
        MoveItConfigsBuilder(ROBOT_NAME, package_name=PACKAGE)
        .robot_description(
            file_path=robot_description_file or f"config/{ROBOT_NAME}.urdf.xacro", mappings={"prefix": prefix}
        )
        .robot_description_semantic(file_path=f"config/{ROBOT_NAME}.srdf")
        .trajectory_execution(file_path="config/moveit_controllers.yaml")
        .joint_limits(file_path="config/joint_limits.yaml")
        .planning_pipelines(pipelines=PLANNING_PIPELINES)
    )
    config = builder.to_moveit_configs()

    urdf = ET.fromstring(str(config.robot_description["robot_description"]))
    srdf = config.robot_description_semantic["robot_description_semantic"]
    config.robot_description_semantic["robot_description_semantic"] = _adapt_srdf(
        srdf, prefix, urdf.get("name"), _urdf_root(urdf), virtual_joint_parent
    )
    _adapt_joint_limits(config.joint_limits, prefix)
    _adapt_controllers(config.trajectory_execution, prefix, controller_name)
    return config


def ros2_controllers_params(prefix: str = "", controller_name: str = DEFAULT_CONTROLLER_NAME) -> dict:
    """Return config/ros2_controllers.yaml (for mock hardware) with the prefix and controller name applied.

    The keys use "/**/" so the file also matches when the controller manager runs in a namespace.
    """
    path = Path(get_package_share_directory(PACKAGE)) / "config" / "ros2_controllers.yaml"
    params = yaml.safe_load(path.read_text())

    cm = params["controller_manager"]["ros__parameters"]
    cm[controller_name] = cm.pop(DEFAULT_CONTROLLER_NAME)
    controller = params.pop(DEFAULT_CONTROLLER_NAME)
    controller["ros__parameters"]["joints"] = [prefix + j for j in controller["ros__parameters"]["joints"]]
    params[controller_name] = controller
    return {f"/**/{name}": value for name, value in params.items()}


def _urdf_root(root: ET.Element) -> str:
    # Top-level elements only: <ros2_control> also contains <joint> elements
    children = {j.find("child").get("link") for j in root.findall("joint")}
    roots = [link.get("name") for link in root.findall("link") if link.get("name") not in children]
    if len(roots) != 1:
        raise ValueError(f"Robot description must have exactly one root link, found {roots}")
    return roots[0]


def _adapt_srdf(srdf: str, prefix: str, robot_name: str, root_link: str, virtual_joint_parent: str | None) -> str:
    root = ET.fromstring(str(srdf))
    root.set("name", robot_name)  # MoveIt warns when the SRDF and URDF robot names differ
    for joint in root.iter("joint"):  # group members and group_state values
        joint.set("name", prefix + joint.get("name"))
    for link in root.iter("link"):
        link.set("name", prefix + link.get("name"))
    for pair in root.iter("disable_collisions"):
        pair.set("link1", prefix + pair.get("link1"))
        pair.set("link2", prefix + pair.get("link2"))
    for chain in root.iter("chain"):
        chain.set("base_link", prefix + chain.get("base_link"))
        chain.set("tip_link", prefix + chain.get("tip_link"))
    for end_effector in root.iter("end_effector"):
        end_effector.set("parent_link", prefix + end_effector.get("parent_link"))

    for virtual_joint in root.findall("virtual_joint"):
        if virtual_joint_parent:
            virtual_joint.set("parent_frame", virtual_joint_parent)
            virtual_joint.set("child_link", root_link)
        else:
            root.remove(virtual_joint)
    return ET.tostring(root, encoding="unicode")


def _adapt_joint_limits(joint_limits: dict, prefix: str) -> None:
    limits = joint_limits["robot_description_planning"]["joint_limits"]
    for name in list(limits):
        limits[prefix + name] = limits.pop(name)


def _adapt_controllers(trajectory_execution: dict, prefix: str, controller_name: str) -> None:
    manager = trajectory_execution["moveit_simple_controller_manager"]
    controller = copy.deepcopy(manager.pop(DEFAULT_CONTROLLER_NAME))
    controller["joints"] = [prefix + j for j in controller["joints"]]
    manager[controller_name] = controller
    manager["controller_names"] = [
        controller_name if name == DEFAULT_CONTROLLER_NAME else name for name in manager["controller_names"]
    ]
