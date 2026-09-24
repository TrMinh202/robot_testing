# Hướng dẫn cài đặt và chạy — Mô phỏng Skill Humanoid Robot (bench MHU)

Tài liệu này hướng dẫn chạy **cả 2 bản mô phỏng** đã dựng dựa trên
`data/Bao_cao_Kien_truc_Testing_Skill_Humanoid_Robot_v4_bench_MHU.docx`:

| Phần | Là gì | Khi nào dùng |
|---|---|---|
| **A. `skill_sim/`** | Mô phỏng thuần Python (không cần ROS 2/robot thật) | Demo chính cho báo cáo — luôn chạy ổn định, không cần cài gì nặng |
| **B. `ros2_sim/`** | ROS 2 Humble + MoveIt 2 điều khiển UR5e (mock hardware) trong Docker, xem qua RViz | Minh hoạ đường đi lên **robot thật** — nặng hơn, cần Docker, có thể nhạy với tài nguyên máy |

Nên chạy **Phần A trước** (5 phút, chắc chắn chạy được), sau đó thử **Phần B**
nếu muốn xem robot ảo di chuyển thật qua MoveIt 2.

---

## Phần A — Mô phỏng Python thuần

### A.1. Yêu cầu

- Python 3.10 trở lên (máy này đang có Python 3.13).
- Không cần cài ROS 2, không cần Docker.

### A.2. Cài đặt

Mở terminal (PowerShell) tại thư mục gốc dự án:

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing
pip install -r requirements.txt
```

Thư viện duy nhất cần là `PyYAML`.

> Nếu lệnh `python` báo lỗi "not found" hoặc mở Microsoft Store, dùng `py`
> thay cho `python` trong các lệnh bên dưới (`py -m pip install -r requirements.txt`, v.v.).

### A.3. Chạy

```powershell
# Kich ban thanh cong: popup canh bao -> cham OK -> vao Cai dat -> nhan HOME
python run_demo.py

# Kich ban co y loi, de xem co che dung som khi 1 skill FAILED
python run_demo.py --fail-demo
```

Kết quả mong đợi (rút gọn):

```
Cac skill dang co trong Registry:
  - skill.tap_element  v1.0  [released]
  - skill.press_hardkey  v1.0  [released]

=== Chay kich ban: WARN_POPUP_ACK ===
...
=== Kich ban KET THUC: SUCCESS ===
```

Chi tiết kiến trúc, cách tự thêm một skill mới (ví dụ `WaitForElement`) để
minh hoạ đúng luận điểm "thêm skill không ảnh hưởng skill cũ": xem
[SIMULATION_README.md](SIMULATION_README.md).

---

## Phần B — ROS 2 + MoveIt 2 + UR5e (Docker)

### B.1. Yêu cầu

- **Docker Desktop** đã cài và đang chạy trên Windows.
- Máy có ít nhất ~4 CPU / 6GB RAM rảnh cho Docker (vào Docker Desktop →
  Settings → Resources để kiểm tra/tăng nếu cần).
- Kết nối mạng để tải image + gói apt lần đầu (~1-2GB).

### B.2. Kiểm tra Docker Desktop đang chạy

```powershell
docker info
```

Nếu báo lỗi "cannot connect to the docker API" → mở ứng dụng **Docker
Desktop** (Start menu), đợi icon cá voi ở khay hệ thống hết animation rồi
chạy lại `docker info`.

### B.3. Build image (chỉ cần làm 1 lần, ~10-15 phút)

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
docker compose build
```

Lệnh này tải Ubuntu 22.04 + ROS 2 Humble + MoveIt 2 + gói UR (Universal
Robots) + thư viện `pymoveit2`, rồi build 2 package tự viết
(`mhu_skill_interfaces`, `mhu_skills`).

### B.4. Khởi động container

> **Lưu ý:** mọi lệnh `docker compose ...` ở Phần B đều phải chạy khi đang
> đứng trong thư mục `ros2_sim` (nơi có file `docker-compose.yml`). Nếu mở
> terminal mới hoặc lỡ `cd` đi chỗ khác, chạy lại
> `cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim` trước, nếu
> không sẽ gặp lỗi `no configuration file provided: not found`.

```powershell
docker compose up -d
```

Kiểm tra container đã chạy:

```powershell
docker ps --filter "name=mhu_ros2_sim"
```

### B.5. Khởi động toàn bộ stack ROS 2 (trong container)

> ⚠️ **Quy tắc bắt buộc:** MỌI lệnh `docker exec` vào container này ở Phần B
> đều phải có `-u ubuntu`. Nếu quên, lệnh sẽ chạy bằng `root` thay vì
> `ubuntu`, và ROS 2 sẽ **treo im lặng không báo lỗi** khi 2 user khác nhau
> cùng giao tiếp qua Fast-DDS (xem mục Xử lý sự cố). Tất cả lệnh trong tài
> liệu này đã có sẵn `-u ubuntu` — chỉ cần copy nguyên văn.

Mặc định chạy ở **chế độ nhẹ** (không bật RViz, tắt MoveIt Servo, giảm tần
số `/joint_states`) để đỡ tốn tài nguyên và ổn định hơn:

```powershell
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```

Script này tự làm 3 việc theo đúng thứ tự (mỗi bước tự đợi bước trước sẵn
sàng): `ur_control` (mock hardware) → `ur_moveit` (move_group) →
`mhu_skills` (mock màn hình MHU + 2 skill action server). Mất khoảng
30-40 giây. Xem tiến trình:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "cat /tmp/start_stack_stdout.log"
```

Khi thấy dòng **"Da khoi dong xong."** là sẵn sàng.

### B.6. (Tuỳ chọn) Xem robot qua trình duyệt (RViz)

Muốn *nhìn thấy* UR5e di chuyển thay vì chỉ đọc log, chạy stack với RViz
bật lên (nặng hơn — RViz vẽ 3D bằng phần mềm nên tốn CPU đáng kể):

```powershell
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "WITH_RVIZ=1 bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```

(Nếu đã chạy chế độ nhẹ ở B.5 rồi, không cần chạy lại lệnh trên trừ khi
muốn bật RViz — bỏ qua bước này cũng chạy kịch bản bình thường được, chỉ
là không xem trực quan được.)

Mở trình duyệt tới:

```
http://localhost:6080/vnc.html
```

Bấm **Connect** — bạn sẽ thấy màn hình desktop ảo với cửa sổ RViz hiển thị
cánh tay UR5e.

### B.7. Chạy kịch bản

Mở một cửa sổ PowerShell **khác** (không đóng container), nhớ `-u ubuntu`:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_ack.yaml"
```

Nếu terminal in ra các dòng `[feedback] LOCATING/APPROACHING/TOUCHING/VERIFYING`
rồi kết thúc bằng `Kich ban KET THUC: SUCCESS` — vậy là **đã chạy đúng**,
kể cả khi bạn không mở RViz để xem. Nếu có mở RViz (bước B.6), bạn sẽ thấy
UR5e di chuyển tới từng vị trí "nút" theo đúng kịch bản cùng lúc.

Kịch bản lỗi cố ý:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_fail_demo.yaml"
```

### B.8. Dừng lại

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
docker compose stop
```

(`docker compose down` nếu muốn xoá luôn container — lần sau cần build lại
phần `colcon build` bên trong, xem mục Xử lý sự cố bên dưới.)

Chi tiết kiến trúc, ánh xạ file ↔ báo cáo: xem
[ros2_sim/README_ROS2.md](ros2_sim/README_ROS2.md).

---

## Xử lý sự cố

### `no configuration file provided: not found`
Đang đứng sai thư mục — lệnh `docker compose` cần chạy trong `ros2_sim`
(nơi có `docker-compose.yml`), không phải ở thư mục gốc dự án:

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
```

rồi chạy lại lệnh `docker compose ...`.

### "docker: command not found" hoặc Docker Desktop không mở được
Cài lại/mở lại Docker Desktop, đợi hoàn tất khởi động (biểu tượng cá voi ở
khay hệ thống không còn animation) rồi thử lại `docker info`.

### Sau `docker compose down` rồi `up` lại, chạy scenario báo thiếu package/lệnh
Thư mục `install/`, `build/` bên trong container **không được lưu lại** khi
container bị xoá (chỉ `src/` được mount từ máy Windows). Cần build lại:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && cd /home/ubuntu/ros2_ws && rm -rf build install log && colcon build --symlink-install"
```

rồi chạy lại bước B.5.

### RViz không hiện (báo lỗi Qt/display trong log)
Chỉ xảy ra khi chạy với `WITH_RVIZ=1` (bước B.6). `start_stack.sh` đã tự
set `DISPLAY=:1` khi có `WITH_RVIZ=1`; nếu vẫn lỗi, khởi động lại toàn bộ
bằng `docker compose down && docker compose up -d` rồi làm lại từ B.5.

### Chạy `scenario_runner_node` xong không thấy gì / treo (không có phản hồi, không báo lỗi)
**Nguyên nhân hầu hết là do quên `-u ubuntu`.** `start_stack.sh` chạy các
skill server bằng user `ubuntu`; nếu lệnh chạy `scenario_runner_node` của
bạn KHÔNG có `-u ubuntu` (mặc định thành `root`), Fast-DDS (cơ chế giao
tiếp ngầm của ROS 2) sẽ treo im lặng vì 2 user khác nhau tranh chấp vùng
nhớ chia sẻ (`/dev/shm`). Cách sửa:

1. Kiểm tra lại đúng nguyên văn lệnh có `-u ubuntu` chưa (so với B.7 ở trên).
2. Dừng tiến trình đang treo và dọn rác `/dev/shm` từ lần chạy sai user
   trước đó:
   ```powershell
   docker exec mhu_ros2_sim bash -lc "pkill -9 -f scenario_runner_node; sudo find /dev/shm -maxdepth 1 -user root -delete"
   ```
3. Chạy lại đúng lệnh có `-u ubuntu` ở bước B.7.

Nếu đã chắc chắn dùng đúng `-u ubuntu` mà vẫn treo, xem thêm mục "Sự cố đã
gặp khi làm bản này" trong `ros2_sim/README_ROS2.md`, hoặc dùng **Phần A
(Python thuần)** để demo — luôn chạy ổn định và minh hoạ đúng cùng kiến trúc.

### `python` mở Microsoft Store thay vì chạy
Dùng `py` thay cho `python` trong mọi lệnh ở Phần A.
