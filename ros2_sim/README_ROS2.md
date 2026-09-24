# Mô phỏng "thật" bằng ROS 2 + MoveIt 2 (UR5e) — bench MHU

Đây là bản mô phỏng dùng **ROS 2 Humble + MoveIt 2 + UR5e** thật (không phải
giả lập bằng code Python thuần như ở `skill_sim/`), bám đúng chuỗi kiến trúc
nêu ở mục 8.5 của báo cáo:

```
Executor (skill) -> ROS 2 Action -> MoveIt 2 -> ros2_control -> Hardware Interface -> Dong co
```

Toàn bộ chạy trong Docker container (`tiryoh/ros2-desktop-vnc:humble` +
MoveIt 2 + gói UR chính thức), dùng **UR5e với mock hardware** đóng vai
"cánh tay chạm màn hình" — khi có robot thật, chỉ cần đổi launch argument
(`use_mock_hardware:=false`, `robot_ip:=...`), không phải sửa code skill.
Mặc định chạy ở **chế độ nhẹ** (không bật RViz/MoveIt Servo, `/joint_states`
hạ xuống 125Hz) để đỡ tốn tài nguyên; có thể bật RViz để xem trực quan khi
cần (xem [HUONG_DAN_CAI_DAT_VA_CHAY.md](../HUONG_DAN_CAI_DAT_VA_CHAY.md)).

## ⚠️ Quy tắc quan trọng nhất: LUÔN dùng `-u ubuntu`

**Mọi lệnh `docker exec` vào container này đều phải có `-u ubuntu`.**
Container chạy noVNC bằng user `ubuntu`, và `start_stack.sh` cũng chạy bằng
`ubuntu`. Nếu bạn chạy một lệnh khác (ví dụ `scenario_runner_node`) mà quên
`-u ubuntu` — mặc định `docker exec` sẽ chạy bằng **`root`** — thì Fast-DDS
(cơ chế giao tiếp ngầm của ROS 2) sẽ **treo im lặng, không báo lỗi gì**, vì
nó dùng shared-memory (`/dev/shm`) để giao tiếp giữa các tiến trình, và một
tiến trình `root` sẽ không truy cập được đúng cách vào vùng nhớ chia sẻ đã
được tiến trình `ubuntu` tạo trước đó (và ngược lại).

Đây chính là nguyên nhân của hiện tượng "chạy code nhưng không thấy gì" hay
gặp nhất khi làm theo hướng dẫn này — **luôn kiểm tra lại `-u ubuntu`
trước khi báo lỗi treo.**

## Kiến trúc / ánh xạ vào mã nguồn

| Thư mục / file | Vai trò |
|---|---|
| `ros2_ws/src/mhu_skill_interfaces/` | Định nghĩa `TapElement.action`, `PressHardKey.action` (mục 8.4) và các `.srv` cho mock MHU |
| `ros2_ws/src/mhu_skills/mhu_skills/mock_mhu_node.py` | Mock màn hình MHU qua ROS 2 service (bản ROS 2 của `skill_sim/execution_layer/virtual_mhu.py`) |
| `ros2_ws/src/mhu_skills/mhu_skills/tap_element_server.py` | Action server TapElement, gọi MoveIt 2 qua thư viện [`pymoveit2`](https://github.com/AndrejOrsula/pymoveit2) |
| `ros2_ws/src/mhu_skills/mhu_skills/press_hardkey_server.py` | Action server PressHardKey |
| `ros2_ws/src/mhu_skills/mhu_skills/scenario_runner_node.py` | Lớp 1 – Scenario Runner, đọc file kịch bản `.yaml`, gọi action theo thứ tự |
| `ros2_ws/src/mhu_skills/config/button_poses.yaml` | "Hiệu chuẩn màn hình–robot" (mục 8.5): map tên nút → pose Cartesian của UR5e |
| `ros2_ws/src/mhu_skills/scenarios/*.yaml` | Kịch bản kiểm thử (mục 8.8) |
| `ros2_ws/src/mhu_skills/scripts/start_stack.sh` | Script khởi động cả 3 tầng đúng thứ tự, mặc định chạy nhẹ |

## Cài đặt và chạy

Xem hướng dẫn từng bước, đầy đủ ở
**[HUONG_DAN_CAI_DAT_VA_CHAY.md](../HUONG_DAN_CAI_DAT_VA_CHAY.md), Phần B**.
Tóm tắt:

```bash
cd ros2_sim
docker compose build     # ~10-15 phut lan dau
docker compose up -d
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
# doi ~30s, kiem tra:
docker exec -u ubuntu mhu_ros2_sim bash -lc "cat /tmp/start_stack_stdout.log"

# chay kich ban - CHU Y -u ubuntu:
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_ack.yaml"
```

Muốn xem UR5e di chuyển trực quan qua RViz (nặng hơn, tốn thêm CPU):

```bash
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "WITH_RVIZ=1 bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```

rồi mở trình duyệt tới `http://localhost:6080/vnc.html`.

Kịch bản lỗi cố ý (không có cảnh báo nào được kích hoạt trước):

```bash
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_fail_demo.yaml"
```

## Đã kiểm chứng những gì

- `move_group` (MoveIt 2) lên thành công, báo "You can start planning now!".
- Tất cả pose trong `button_poses.yaml` đều có lời giải IK hợp lệ, UR5e
  planning + execution thành công qua MoveIt 2 (đã xác nhận bằng ảnh chụp
  RViz lúc tay máy di chuyển tới từng vị trí).
- Kịch bản `warn_popup_ack.yaml` chạy **SUCCESS** hết cả 3 bước (2×TapElement
  + 1×PressHardKey), chạy lại nhiều lần liên tiếp đều ổn định (chế độ nhẹ,
  không RViz).
- Kịch bản `warn_popup_fail_demo.yaml` dừng đúng lúc và báo `FAILED:
  TARGET_NOT_FOUND` như thiết kế.

## Sự cố đã gặp khi làm bản này (và nguyên nhân thật sự)

Ban đầu gặp hiện tượng: `scenario_runner_node` treo hoàn toàn ở lần gọi
service/action đầu tiên, không báo lỗi, dù `tap_element_server` và
`press_hardkey_server` vẫn chạy bình thường. Đã nghi oan và loại trừ nhiều
thứ trước khi tìm ra nguyên nhân thật:

- ❌ Không phải do RViz (vẫn treo khi tắt RViz).
- ❌ Không phải do CPU quá tải (`/joint_states` đã hạ xuống 125Hz, RViz tắt,
  CPU nhàn 84%, vẫn treo).
- ❌ Không phải do gộp/tách action server, callback group, hay RMW
  (Fast-DDS vs Cyclone DDS).
- ❌ Không phải do container "bẩn" hay Docker Desktop cần khởi động lại.
- ✅ **Nguyên nhân thật: chạy lệnh `scenario_runner_node` bằng `docker exec`
  KHÔNG có `-u ubuntu`** (mặc định thành `root`), trong khi các skill server
  chạy bằng `ubuntu` (qua `start_stack.sh`). Hai user khác nhau dùng chung
  Fast-DDS shared-memory transport (`/dev/shm`) gây xung đột quyền và treo
  im lặng. Thêm `-u ubuntu` vào lệnh là hết treo ngay, chạy ổn định nhiều
  lần liên tiếp.

Nếu vẫn gặp treo dù đã đúng `-u ubuntu`: dọn file rác trong `/dev/shm` từ
những lần chạy sai user trước đó rồi thử lại:

```bash
docker exec mhu_ros2_sim bash -lc "sudo find /dev/shm -maxdepth 1 -user root -delete"
```

## Giới hạn

- `button_poses.yaml` là toạ độ minh hoạ (một "màn hình ảo" đặt trước UR5e),
  không phải toạ độ MHU thật trên bench — khi triển khai thật cần hiệu chuẩn
  lại theo đúng mục 8.5.
- Chưa có camera/OCR thật để tìm phần tử theo chữ/biểu tượng (mục 8.3,
  phương án B) — `mock_mhu_node` đóng vai "nhận biết màn hình" bằng service
  giả lập, y hệt vai trò của `VirtualMHU` bên bản Python.
- Đầu ngón tay dẫn điện, giới hạn lực chạm thật (mục 8.5, 11) chưa được mô
  hình hoá — đây là mô phỏng phần mềm/chuyển động, không phải kiểm chứng an
  toàn phần cứng.
