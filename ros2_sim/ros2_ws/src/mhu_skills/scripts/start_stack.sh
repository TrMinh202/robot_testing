#!/bin/bash
# Khoi dong toan bo stack theo dung thu tu, tranh loi "hang" do khoi dong
# lai move_group giua chung trong khi cac skill server van con song (da gap
# phai khi debug thu cong - xem README_ROS2.md, muc "Loi da gap khi lam").
#
# QUAN TRONG: script nay chay bang user "ubuntu" (docker exec -u ubuntu).
# MOI lenh `docker exec` khac vao container nay (vd de chay
# scenario_runner_node, hay bat cu lenh `ros2 ...` nao) CUNG PHAI dung
# `-u ubuntu`. Neu tron user (vd script nay chay ubuntu nhung lenh khac
# chay root mac dinh), Fast-DDS shared-memory transport (/dev/shm) se bi
# xung dot quyen truy cap giua 2 user va gay TREO IM LANG (khong bao loi)
# ngay o lan goi service/action dau tien - day chinh la nguyen nhan cua
# hien tuong "chay khong thay gi" da gap khi lam ban nay.
#
# Thu tu: ur_control (ros2_control + mock hardware + joint_state_broadcaster)
#      -> ur_moveit (move_group [+ RViz neu WITH_RVIZ=1])
#      -> mhu_skills (mock MHU + 2 skill action server)
#
# Mac dinh CHAY NHE: khong bat RViz (do phan mem ~170-200% CPU chi de ve
# hinh) va tat luon MoveIt Servo (khong dung toi). /joint_states cung da
# duoc ha tu 500Hz xuong 125Hz trong Dockerfile - day la nguon tai CPU
# chinh khien may yeu de bi treo khi chay stack nay.
#
# Chay nhe (mac dinh, khong xem duoc RViz):
#   bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh
# Chay co RViz de xem robot qua http://localhost:6080 (nang hon):
#   WITH_RVIZ=1 bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh
set -e
source /opt/ros/humble/setup.bash
source /home/ubuntu/ros2_ws/install/setup.bash

WITH_RVIZ="${WITH_RVIZ:-0}"
LOG_DIR=/tmp/mhu_sim_logs
mkdir -p "$LOG_DIR"

echo "[1/3] ur_control (mock hardware)..."
ros2 launch ur_robot_driver ur_control.launch.py \
    ur_type:=ur5e robot_ip:=0.0.0.0 use_fake_hardware:=true launch_rviz:=false \
    > "$LOG_DIR/ur_control.log" 2>&1 &
UR_CONTROL_PID=$!

for i in $(seq 1 30); do
    ros2 topic info /joint_states 2>/dev/null | grep -q "Publisher count: 1" && break
    sleep 1
done
echo "    -> /joint_states co publisher (ros2_control san sang)"

if [ "$WITH_RVIZ" = "1" ]; then
    echo "[2/3] ur_moveit (move_group + RViz, WITH_RVIZ=1)..."
    export DISPLAY=:1
    export XAUTHORITY=/home/ubuntu/.Xauthority
else
    echo "[2/3] ur_moveit (move_group, khong RViz - chay nhe)..."
fi
ros2 launch ur_moveit_config ur_moveit.launch.py \
    ur_type:=ur5e use_mock_hardware:=true \
    launch_rviz:="$([ "$WITH_RVIZ" = "1" ] && echo true || echo false)" \
    launch_servo:=false \
    > "$LOG_DIR/ur_moveit.log" 2>&1 &
UR_MOVEIT_PID=$!

for i in $(seq 1 30); do
    grep -q "You can start planning now" "$LOG_DIR/ur_moveit.log" 2>/dev/null && break
    sleep 1
done
echo "    -> move_group san sang"

if [ "$WITH_RVIZ" = "1" ]; then
    # Display kieu "Image" cua RViz (dung cho MHU Screen) luon mo o MOT CUA SO
    # RIENG, khong nhung vao khung 3D chinh - rat de bi "mat" trong desktop ao
    # (nam khuat sau cua so RViz, hoac vi tri mac dinh khong nam trong vung
    # nhin thay). Dung xdotool ghim cua so do vao mot vi tri co dinh, luon
    # thay duoc, moi lan RViz khoi dong.
    echo "    -> dang ghim cua so 'MHU Screen'..."
    export DISPLAY=:1
    export XAUTHORITY=/home/ubuntu/.Xauthority
    (
        for i in $(seq 1 30); do
            WIN_ID=$(xdotool search --name "MHU Screen" 2>/dev/null | head -1)
            if [ -n "$WIN_ID" ]; then
                xdotool windowmove "$WIN_ID" 1420 20
                xdotool windowsize "$WIN_ID" 480 320
                xdotool windowraise "$WIN_ID"
                echo "    -> da ghim cua so 'MHU Screen' o goc tren-phai man hinh"
                break
            fi
            sleep 1
        done
    ) &
fi

echo "[3/3] mhu_skills (mock MHU + skill action servers)..."
ros2 launch mhu_skills skills_bringup.launch.py \
    > "$LOG_DIR/skills_bringup.log" 2>&1 &
SKILLS_PID=$!
sleep 3

echo ""
echo "Da khoi dong xong (che do $([ "$WITH_RVIZ" = "1" ] && echo "CO RViz" || echo "NHE, khong RViz")). PID: ur_control=$UR_CONTROL_PID ur_moveit=$UR_MOVEIT_PID skills=$SKILLS_PID"
echo "Log: $LOG_DIR/*.log"
if [ "$WITH_RVIZ" != "1" ]; then
    echo "(Muon xem robot trong RViz qua http://localhost:6080, dung Ctrl+C roi chay lai voi WITH_RVIZ=1)"
fi
echo ""
echo "Chay kich ban vi du - o MOT terminal/docker exec KHAC, PHAI dung -u ubuntu:"
echo "  docker exec -u ubuntu mhu_ros2_sim bash -lc \"source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_ack.yaml\""
echo ""
echo "LUU Y QUAN TRONG: PHAI dung '-u ubuntu' cho MOI lenh docker exec khac vao"
echo "container nay. Dung sai user (vd de mac dinh la root) se gay treo im lang"
echo "do xung dot quyen tren Fast-DDS shared-memory (/dev/shm)."
echo ""
echo "LUU Y: dung Ctrl+C nhieu lan / kill rieng le tung tien trinh roi khoi dong lai"
echo "mot phan (vd chi restart move_group) trong khi skill server van song - pymoveit2"
echo "giu ket noi action/topic lau dai va co the treo neu doi tac giua chung. Neu can"
echo "khoi dong lai, dung Ctrl+C script nay (dung ca 3) roi chay lai tu dau."
wait
