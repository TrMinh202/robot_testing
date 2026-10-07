# Anh nen: Ubuntu 22.04 + ROS 2 Humble + desktop XFCE qua noVNC (xem trinh
# duyet tai http://localhost:6080), de khong can cai X server tren Windows.
FROM tiryoh/ros2-desktop-vnc:humble

ENV DEBIAN_FRONTEND=noninteractive
ENV ROS_DISTRO=humble

# MoveIt 2 + goi UR (co san URDF + MoveIt config + driver, dung "san" theo
# lua chon UR5e demo, khong phai tu ve robot tu dau) + cong cu build.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ros-humble-moveit \
        ros-humble-ur \
        ros-humble-ur-moveit-config \
        ros-humble-ur-robot-driver \
        ros-humble-moveit-visual-tools \
        python3-colcon-common-extensions \
        python3-rosdep \
        python3-pip \
        python3-yaml \
        python3-pil \
        fonts-dejavu-core \
        xdotool \
        git \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir transforms3d

# Ha tan so /joint_states tu 500Hz (mac dinh cho robot that) xuong 125Hz.
# Day la thay doi giup giam tai chinh: 500Hz buoc moi tien trinh Python
# subscribe topic nay (tap_element_server, press_hardkey_server) xu ly
# ~500 callback/giay, chiem gan 1 core lien tuc dan den de treo khi may
# it tai nguyen. 125Hz van du muot cho mo phong "cham nut", nhe hon nhieu.
RUN sed -i 's/update_rate: 500/update_rate: 125/' \
    /opt/ros/humble/share/ur_robot_driver/config/ur5e_update_rate.yaml

# Them san 2 display vao file RViz mac dinh cua ur_moveit_config: diem nut
# da hieu chuan (ButtonMarkers) va man hinh MHU gia lap (MHU Screen), cung
# chinh lai goc camera mac dinh - xem scripts/patch_rviz_config.py. Bake
# vao image (thay vi sua tay tren container dang chay) de khong bi mat khi
# container bi xoa/tao lai.
COPY scripts/patch_rviz_config.py /tmp/patch_rviz_config.py
RUN python3 /tmp/patch_rviz_config.py && rm /tmp/patch_rviz_config.py

WORKDIR /home/ubuntu/ros2_ws

# pymoveit2: thu vien python goi MoveGroup cua MoveIt 2 (thay the
# moveit_commander da bi bo trong ROS 2), dung de skill executor dieu khien
# UR5e ma khong phai tu viet MotionPlanRequest bang tay.
RUN mkdir -p src && cd src && \
    git clone --depth 1 --branch main https://github.com/AndrejOrsula/pymoveit2.git

# Cac package tu viet: dinh nghia action/service (mhu_skill_interfaces) va
# mock MHU + skill executor + scenario runner (mhu_skills).
COPY ros2_ws/src/mhu_skill_interfaces src/mhu_skill_interfaces
COPY ros2_ws/src/mhu_skills src/mhu_skills

RUN /bin/bash -lc "source /opt/ros/humble/setup.bash && \
    rosdep update --rosdistro=humble && \
    rosdep install --from-paths src --ignore-src -r -y"

RUN /bin/bash -lc "source /opt/ros/humble/setup.bash && \
    colcon build --symlink-install"

RUN echo 'source /opt/ros/humble/setup.bash' >> /home/ubuntu/.bashrc && \
    echo 'source /home/ubuntu/ros2_ws/install/setup.bash' >> /home/ubuntu/.bashrc
