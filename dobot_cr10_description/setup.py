import os
from glob import glob

from setuptools import setup

package_name = "dobot_cr10_description"

data_files = [
    ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
    ("share/" + package_name, ["package.xml"]),
    (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    (os.path.join("share", package_name, "rviz"), glob("rviz/*.rviz")),
]

data_files.append((os.path.join("share", package_name, "urdf"), glob("urdf/*")))
data_files.append((os.path.join("share", package_name, "meshes"), glob("meshes/*")))

setup(
    name=package_name,
    version="0.0.1",
    packages=[],
    data_files=data_files,
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Daniel Ruan",
    maintainer_email="daniel.ruan@princeton.edu",
    description="Description for Dobot robots for ROS 2",
    license="MIT",
    entry_points={
        "console_scripts": [],
    },
)
