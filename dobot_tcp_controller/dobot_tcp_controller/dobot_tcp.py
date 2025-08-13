from __future__ import annotations

import re
import socket
import struct
import threading
from functools import partial
from math import degrees, radians
from typing import Any

import rclpy
from control_msgs.action import FollowJointTrajectory
from dobot_msgs.srv import StringCmd as StringCmdSrv
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState as JointStateMsg
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from arg_py.datastructures import Buffer
from dobot_tcp_controller.commands import COMMANDS, Command


class DobotController(Node):
    # region Initialization

    def __init__(self, ip: str, name: str = "dobot_controller"):
        super().__init__(name)
        self.ip: str = ip
        self.dashboard_socket: socket.socket | None = None
        self.motion_socket: socket.socket | None = None
        self.feedback_socket: socket.socket | None = None

        self.current_state_buffer = Buffer()

        self.connect()
        self.init_topics()
        self.init_services()
        self.init_actions()

        self.running = True
        self.feedback_thread = threading.Thread(target=self.read_feedback, daemon=True)
        self.feedback_thread.start()

        rclpy.get_default_context().on_shutdown(self._cleanup)

    def init_topics(self) -> None:
        self.publisher_group = ReentrantCallbackGroup()
        self.joint_state_pub = self.create_publisher(
            JointStateMsg, "/joint_states", 10, callback_group=self.publisher_group
        )

    def init_services(self) -> None:
        self.services_group = ReentrantCallbackGroup()
        self.dashboard_command_srv = self.create_service(
            StringCmdSrv,
            f"{self.get_name()}/command_dashboard",
            self.send_dashboard_command_cb,
            callback_group=self.services_group,
        )
        self.motion_command_srv = self.create_service(
            StringCmdSrv,
            f"{self.get_name()}/command_motion",
            self.send_motion_command_cb,
            callback_group=self.services_group,
        )

        [self._create_command_service(cmd) for cmd in COMMANDS]

    def init_actions(self) -> None:
        self.trajectory_action_server = ActionServer(
            self,
            FollowJointTrajectory,
            f"{self.get_name()}/follow_joint_trajectory",
            execute_callback=self.execute_trajectory_cb,
            goal_callback=self.trajectory_goal_cb,
            cancel_callback=self.trajectory_cancel_cb,
            callback_group=self.services_group,
        )

    def _create_command_service(self, command: Command) -> None:
        def callback(request, response, command: Command = command) -> Any:
            try:
                self.logger.info(f"Received {command.name} command")
                command_str = f"{command.name}("

                params = [getattr(request, param) for param in command.params]
                command_str += ",".join(map(str, params))

                for key, value in command.optional_params.items():
                    optional_value = getattr(request, value, None)
                    if optional_value is not None:
                        command_str += f",{key}={str(optional_value)}"

                command_str += ")"

                result = self.send_command(command_str, command.port)
                error_id, return_values, _ = self.parse_response(result)

                if hasattr(response, "success"):
                    setattr(response, "success", error_id == 0)
                if hasattr(response, "message"):
                    setattr(response, "message", result)
                for i, return_name in enumerate(command.returns):
                    if hasattr(response, return_name):
                        setattr(response, return_name, return_values[i])
            except Exception as e:
                self.logger.error(f"Error processing command: {e}")
                if hasattr(response, "success"):
                    setattr(response, "success", False)
                if hasattr(response, "message"):
                    setattr(response, "message", str(e))
            return response

        service_name = f"{self.get_name()}/{command.name}"
        self.create_service(command.service_type, service_name, partial(callback), callback_group=self.services_group)

    def _cleanup(self):
        self.running = False
        self.disconnect()

    @property
    def logger(self):
        return self.get_logger()

    # endregion Initialization

    # region TCP connection

    def connect(self) -> None:
        self.dashboard_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.dashboard_socket.connect((self.ip, 29999))
        self.motion_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.motion_socket.connect((self.ip, 30003))
        self.feedback_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.feedback_socket.connect((self.ip, 30004))
        self.logger.info(f"Connected to Dobot at {self.ip}")

    def disconnect(self) -> None:
        if self.dashboard_socket:
            self.dashboard_socket.close()
            self.dashboard_socket = None
            self.motion_socket.close()
            self.motion_socket = None
            self.feedback_socket.close()
            self.feedback_socket = None
            self.logger.info(f"Disconnected from Dobot at {self.ip}")

    def _recv_exact_feedback(self, size: int) -> bytes:
        buffer = b""
        while len(buffer) < size:
            packet = self.feedback_socket.recv(size - len(buffer))
            if not packet:
                return b""
            buffer += packet
        return buffer

    def read_feedback(self) -> None:
        while self.running:
            try:
                data = self._recv_exact_feedback(1440)
                if not data:
                    return

                timestamp = struct.unpack("<Q", data[32:40])[0]  # in ms
                joint_positions = struct.unpack("<6d", data[432:480])  # in deg
                joint_velocities = struct.unpack("<6d", data[480:528])  # in deg/s
                joint_torques = struct.unpack("<6d", data[1120:1168])  # in Nm?

                joint_state_msg = JointStateMsg()
                # joint_state_msg.header.stamp.sec = int(timestamp / 1000)
                # joint_state_msg.header.stamp.nanosec = int((timestamp % 1000) * 1e6)
                joint_state_msg.header.stamp = self.get_clock().now().to_msg()
                joint_state_msg.name = [f"joint{i + 1}" for i in range(6)]
                joint_state_msg.position = [radians(pos) for pos in joint_positions]
                joint_state_msg.velocity = [radians(vel) for vel in joint_velocities]
                joint_state_msg.effort = joint_torques
                self.joint_state_pub.publish(joint_state_msg)
                self.current_state_buffer.data = joint_positions
            except Exception as e:
                self.logger.error(f"Error reading feedback: {e}")

    def send_command(self, command: str, port: int = 29999) -> str:
        socket = {
            29999: self.dashboard_socket,
            30003: self.motion_socket,
        }.get(port, None)

        if socket is None:
            raise ConnectionError(f"Invalid socket connection, or not connected. Port: {port}")

        socket.sendall(f"{command}\n".encode("utf-8"))
        response = socket.recv(1024).decode("utf-8").strip()
        self.logger.info(f"Sent: {command} | Received: {response}")
        return response

    def _convert_value(self, value: str) -> str | int | float | bool:
        if value.lower() == "true":
            return True
        elif value.lower() == "false":
            return False
        try:
            return float(value) if "." in value else int(value)
        except ValueError:
            return value

    def parse_response(self, response: str) -> tuple[int, list[str | int | float | bool], str]:
        pattern = r"^(-?\d+),\{(.*?)\},(.+);$"
        match = re.match(pattern, response.strip())
        if not match:
            raise ValueError(f"Invalid response format: {response}")

        error_id = int(match.group(1))
        raw_values = match.group(2)
        command = match.group(3)

        values = []
        if raw_values:
            values = [self._convert_value(v) for v in raw_values.split(",")]

        return error_id, values, command

    # endregion TCP connection

    # region Service callbacks

    def send_dashboard_command_cb(
        self, request: StringCmdSrv.Request, response: StringCmdSrv.Response
    ) -> StringCmdSrv.Response:
        try:
            command = request.command
            self.logger.info(f"Received command: {command}")
            result = self.send_command(command, port=29999)
            response.success = True
            response.message = result
        except Exception as e:
            self.logger.error(f"Error processing command: {e}")
            response.success = False
            response.message = str(e)
        return response

    def send_motion_command_cb(
        self, request: StringCmdSrv.Request, response: StringCmdSrv.Response
    ) -> StringCmdSrv.Response:
        try:
            command = request.command
            self.logger.info(f"Received command: {command}")
            result = self.send_command(command, port=30003)
            response.success = True
            response.message = result
        except Exception as e:
            self.logger.error(f"Error processing command: {e}")
            response.success = False
            response.message = str(e)
        return response

    def trajectory_goal_cb(self, goal_request: FollowJointTrajectory.Goal) -> GoalResponse:
        self.logger.info("Received trajectory goal request")
        return GoalResponse.ACCEPT

    def trajectory_cancel_cb(self, goal_handle) -> CancelResponse:
        self.logger.info("Received trajectory cancel request")
        return CancelResponse.ACCEPT

    async def execute_trajectory_cb(self, goal_handle: FollowJointTrajectory) -> FollowJointTrajectory.Result:
        self.logger.info("Executing trajectory")

        trajectory = goal_handle.request.trajectory
        assert isinstance(trajectory, JointTrajectory)

        if not trajectory.points:
            self.logger.warn("Received empty trajectory")
            goal_handle.abort()
            return FollowJointTrajectory.Result()

        try:
            tolerance = 0.01  # radians

            for point in trajectory.points:
                assert isinstance(point, JointTrajectoryPoint)
                joint_positions = point.positions
                command = f"ServoJ({','.join(map(str, [degrees(pos) for pos in joint_positions]))})"
                self.motion_socket.sendall(command.encode("utf-8"))
                self.logger.info(f"Sent command: {command}")

                while True:
                    current_state = self.current_state_buffer.data
                    if all(abs(a - g) < tolerance for a, g in zip(current_state, joint_positions)):
                        break
                    await rclpy.sleep(0.01)

                goal_handle.succeed()
                return FollowJointTrajectory.Result()
        except Exception as e:
            self.logger.error(f"Error executing trajectory: {e}")
            goal_handle.abort()
            return FollowJointTrajectory.Result()

    # endregion Service callbacks


def main(args=None):
    rclpy.init(args=args)
    node = None

    try:
        node = DobotController(ip="192.168.6.188")

        node.logger.info(f"Initialized Dobot controller node at {node.ip}")

        executor = MultiThreadedExecutor(num_threads=4)
        executor.add_node(node)
        executor.spin()

    except Exception as e:
        if node is not None:
            node.logger.error(f"Unhandled exception in Dobot controller: {e}")
        else:
            print(f"Fatal error starting Dobot controller: {e}", flush=True)
            import traceback

            traceback.print_exc()
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
