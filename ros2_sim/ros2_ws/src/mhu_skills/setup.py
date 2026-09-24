import os
from glob import glob

from setuptools import find_packages, setup

package_name = "mhu_skills"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
        (os.path.join("share", package_name, "scenarios"), glob("scenarios/*.yaml")),
        (os.path.join("share", package_name, "config"), glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="demo_robot_testing",
    maintainer_email="trananhminh110502@gmail.com",
    description="Mock MHU + skill action servers (TapElement, PressHardKey) + Scenario Runner ROS 2",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "mock_mhu_node = mhu_skills.mock_mhu_node:main",
            "tap_element_server = mhu_skills.tap_element_server:main",
            "press_hardkey_server = mhu_skills.press_hardkey_server:main",
            "scenario_runner_node = mhu_skills.scenario_runner_node:main",
            "pose_markers_node = mhu_skills.pose_markers_node:main",
        ],
    },
)
