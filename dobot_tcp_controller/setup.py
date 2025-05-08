import os
from glob import glob

from setuptools import find_packages, setup

package_name = "dobot_tcp_controller"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Daniel Ruan",
    maintainer_email="daniel.ruan@princeton.edu",
    description="TCP controller for Dobot robots",
    license="MIT",
    entry_points={
        "console_scripts": ["dobot_tcp = dobot_tcp_controller.dobot_tcp:main"],
    },
)
