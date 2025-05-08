# ruff: noqa: E501

from dataclasses import dataclass, field
from typing import Type

from dobot_msgs.srv import (
    GetJoints,
    GetPose,
    GetRobotMode,
    MoveJoints,
    MovePose,
    SetInt,
    SetPayload,
)
from std_srvs.srv import Trigger


@dataclass
class Command:
    port: int
    service_type: Type
    name: str
    params: list[str] = field(default_factory=list)
    optional_params: dict[str, str] = field(default_factory=dict)
    returns: list[str] = field(default_factory=list)


COMMANDS: list[Command] = [
    Command(29999, Trigger, "EnableRobot"),
    Command(29999, Trigger, "DisableRobot"),
    Command(29999, Trigger, "ClearError"),
    Command(29999, Trigger, "ResetRobot"),
    Command(29999, Trigger, "PowerOn"),
    Command(29999, Trigger, "EmergencyStop"),
    Command(29999, Trigger, "StartDrag"),
    Command(29999, Trigger, "StopDrag"),
    Command(29999, SetInt, "SpeedFactor", ["value"]),
    Command(29999, SetInt, "SpeedJ", ["value"]),
    Command(29999, SetInt, "SpeedL", ["value"]),
    Command(29999, SetInt, "AccJ", ["value"]),
    Command(29999, SetInt, "AccL", ["value"]),
    Command(29999, SetInt, "User", ["value"]),
    Command(29999, SetInt, "Tool", ["value"]),
    Command(29999, SetInt, "CP", ["value"]),
    Command(29999, SetInt, "SetCollisionLevel", ["value"]),
    Command(29999, GetRobotMode, "RobotMode", [], {}, ["mode"]),
    Command(29999, SetPayload, "SetPayload", ["weight", "inertia"]),
    Command(29999, GetPose, "GetPose", [], {}, ["x", "y", "z", "rx", "ry", "rz"]),
    Command(29999, GetJoints, "GetAngle", [], {}, ["j1", "j2", "j3", "j4", "j5", "j6"]),
    Command(30003, MovePose, "MovJ", ["x", "y", "z", "rx", "ry", "rz"], {"SpeedJ": "speed"}),
    Command(30003, MovePose, "MovL", ["x", "y", "z", "rx", "ry", "rz"], {"SpeedL": "speed"}),
    Command(30003, MoveJoints, "JointMovJ", ["j1", "j2", "j3", "j4", "j5", "j6"], {"SpeedJ": "speed"}),
    Command(30003, Trigger, "Sync"),
]
