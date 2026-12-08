#!/usr/bin/env python3
#
# Copyright (c) 2026, United States Government, as represented by the
# Administrator of the National Aeronautics and Space Administration.
#
# All rights reserved.
#
# This software is licensed under the Apache License, Version 2.0
# (the "License"); you may not use this file except in compliance with the
# License. You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.


from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import (
    Command,
    FindExecutable,
    LaunchConfiguration,
    PathJoinSubstitution,
)
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterFile, ParameterValue
from ament_index_python.packages import get_package_share_directory
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    declared_arguments = []

    declared_arguments.append(
        DeclareLaunchArgument(
            "sim_ignition",
            default_value="false",
            description="Start robot in ignition simulator.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "use_mock_hardware",
            default_value="true",
            description="Start robot with simulated hardware mirroring command to its states.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "tf_prefix",
            default_value="",
            description="tf_prefix of the joint names, useful for \
        multi-robot setup. If changed, also joint names in the controllers' configuration \
        have to be updated.",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "ns",
            default_value="",
            description="Namespace for the hardware robot",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "controller_prefix",
            default_value="",
            description="prefix used in the yaml controllers files",
        )
    )
    declared_arguments.append(
        DeclareLaunchArgument(
            "include_ur",
            default_value="true",
            description="Whether to include the UR controllers in the controller manager launch.",
        )
    )

    # Initialize Arguments
    sim_ignition = LaunchConfiguration("sim_ignition")
    use_mock_hardware = LaunchConfiguration("use_mock_hardware")
    tf_prefix = LaunchConfiguration("tf_prefix")
    ns = LaunchConfiguration("ns")
    include_ur = LaunchConfiguration("include_ur")

    # Each controller manager node will need a slightly different robot description to ensure that the
    # manager only loads hardware resources for _exactly_ what it needs at construction time. This is
    # due to the fact that the controller managers's resource manager is not paramerizable in Humble,
    # so by default it will attempt to load all hardware interfaces defined in the ros2 control xacro.
    # In this case the full robot description is used
    robot_description_package = "wilbur_description"
    robot_description_file = "wilbur.urdf.xacro"

    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name="xacro")]),
            " ",
            PathJoinSubstitution([FindPackageShare(robot_description_package), "urdf", robot_description_file]),
            " ",
            "sim_ignition:=",
            sim_ignition,
            " ",
            "use_mock_hardware:=",
            use_mock_hardware,
            " ",
            "tf_prefix:=",
            tf_prefix,
            " ",
            "ns:=",
            ns,
            " ",
            "include_ur:=",
            include_ur,
            " ",
        ]
    )
    robot_description = {"robot_description": ParameterValue(value=robot_description_content, value_type=str)}

    # helper function to get controllers files that we might need
    def GetControllersFile(file_name):
        return PathJoinSubstitution(
            [
                get_package_share_directory("wilbur_deploy"),
                "config",
                file_name,
            ]
        )

    # contains update rate
    controllers_common = GetControllersFile("controllers_common.yaml")
    # controllers for the warthog
    controllers_w200 = GetControllersFile("controllers_w200.yaml")

    parameters = [robot_description, 
                  ParameterFile(controllers_common, allow_substs=True),
                  ParameterFile(controllers_w200, allow_substs=True),]

    if include_ur.perform({}) == "true":
        # controllers for the ur
        controllers_ur = GetControllersFile("controllers_ur.yaml")
        parameters.append(ParameterFile(controllers_ur, allow_substs=True))

        # controllers for the gripper
        controllers_hande = GetControllersFile("controllers_hande.yaml")
        parameters.append(ParameterFile(controllers_hande, allow_substs=True))

    # Declare nodes
    nodes = []

    # start the controller manager node with all of the controller config files
    control_node = Node(
        package="controller_manager",
        executable="ros2_control_node",
        parameters=parameters,
        output="both",
    )
    nodes.append(control_node)

    return LaunchDescription(declared_arguments + nodes)
