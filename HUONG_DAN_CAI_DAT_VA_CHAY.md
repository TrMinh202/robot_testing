# Hướng dẫn cài đặt và chạy — Mô phỏng Skill Humanoid Robot (bench MHU)

Tài liệu này hướng dẫn chạy **cả 2 bản mô phỏng** đã dựng dựa trên
`data/Bao_cao_Kien_truc_Testing_Skill_Humanoid_Robot_v4_bench_MHU.docx`:

| Phần | Là gì | Khi nào dùng |
|---|---|---|
| **A. `skill_sim/`** | Mô phỏng thuần Python (không cần ROS 2/robot thật) | Demo chính cho báo cáo — luôn chạy ổn định, không cần cài gì nặng |
| **B. `ros2_sim/`** | ROS 2 Humble + MoveIt 2 điều khiển UR5e (mock hardware) trong Docker, xem qua RViz, có cả "màn hình MHU" giả lập | Minh hoạ đường đi lên **robot thật** — nặng hơn, cần Docker |

Nên chạy **Phần A trước** (5 phút, chắc chắn chạy được), sau đó làm **Phần B**
nếu muốn xem robot ảo di chuyển thật qua MoveIt 2 kèm màn hình MHU giả lập.

---

## Phần A — Mô phỏng Python thuần

### A.1. Yêu cầu

- Python 3.10 trở lên (máy này đang có Python 3.13).
- Không cần cài ROS 2, không cần Docker.

### A.2. Cài đặt

Mở terminal (PowerShell hoặc terminal trong VSCode: `Terminal → New Terminal`)
tại thư mục gốc dự án:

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

# Kich ban dung them skill Swipe (vuot man hinh)
python run_demo.py --scenario warn_popup_history.yaml
```

Kết quả mong đợi (rút gọn):

```
Cac skill dang co trong Registry:
  - skill.tap_element  v1.0  [released]
  - skill.press_hardkey  v1.0  [released]
  - skill.swipe  v1.0  [released]

=== Chay kich ban: WARN_POPUP_ACK ===
...
=== Kich ban KET THUC: SUCCESS ===
```

Chi tiết kiến trúc, cách tự thêm một skill mới để minh hoạ đúng luận điểm
"thêm skill không ảnh hưởng skill cũ": xem
[SIMULATION_README.md](SIMULATION_README.md) và
[HUONG_DAN_THEM_SKILL.md](HUONG_DAN_THEM_SKILL.md).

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

### B.3. Build image

> **Lưu ý:** mọi lệnh `docker compose ...` đều phải chạy khi đang đứng trong
> thư mục `ros2_sim` (nơi có file `docker-compose.yml`). Nếu mở terminal mới
> hoặc lỡ `cd` đi chỗ khác, `cd` lại trước, nếu không sẽ gặp lỗi
> `no configuration file provided: not found`.

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
docker compose build
```

Lần đầu mất ~10-15 phút (tải Ubuntu 22.04 + ROS 2 Humble + MoveIt 2 + gói UR
+ `pymoveit2`, build 2 package tự viết). Mỗi khi `Dockerfile` bị sửa (ví dụ
thêm gói mới), cần chạy lại lệnh này — thường build lại gần như từ đầu vì
Docker không cache được khi dòng lệnh cài gói apt thay đổi.

### B.4. Khởi động container

```powershell
docker compose up -d
```

Kiểm tra container đã chạy:

```powershell
docker ps --filter "name=mhu_ros2_sim"
```

### B.5. Build workspace bên trong container (chỉ cần khi container MỚI)

Thư mục `install/`, `build/` bên trong container **không được lưu lại** khi
container bị xoá (`docker compose down`) — chỉ thư mục `src/` được đồng bộ
từ máy Windows. Nếu vừa tạo container mới (sau `docker compose down` rồi
`up`, hoặc lần đầu tiên), build lại:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && cd /home/ubuntu/ros2_ws && rm -rf build install log && colcon build --symlink-install"
```

(Nếu chỉ `docker compose stop` rồi `start`/`up` lại — không `down` — thì
`install/` vẫn còn, có thể bỏ qua bước này.)

### B.6. Khởi động toàn bộ stack ROS 2

> ⚠️ **Quy tắc bắt buộc:** MỌI lệnh `docker exec` vào container này ở Phần B
> đều phải có `-u ubuntu`. Nếu quên, lệnh sẽ chạy bằng `root` thay vì
> `ubuntu`, và ROS 2 sẽ **treo im lặng không báo lỗi** (xem mục Xử lý sự cố).
> Tất cả lệnh trong tài liệu này đã có sẵn `-u ubuntu` — chỉ cần copy
> nguyên văn.

Khởi động **có RViz** (để xem robot + màn hình MHU giả lập — khuyến nghị):

```powershell
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "WITH_RVIZ=1 bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```

Hoặc khởi động **chế độ nhẹ**, không RViz, chỉ xem qua log terminal (ít tốn
tài nguyên hơn, dùng khi máy yếu hoặc chỉ cần kiểm tra logic):

```powershell
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```

Script mất khoảng 30-40 giây (có RViz thì lâu hơn vài giây để ghim cửa sổ
màn hình MHU). Xem tiến trình:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "cat /tmp/start_stack_stdout.log"
```

Khi thấy dòng **"Da khoi dong xong."** là sẵn sàng. Nếu chạy với
`WITH_RVIZ=1`, sẽ có thêm dòng **"da ghim cua so 'MHU Screen'..."**.

### B.7. Xem qua trình duyệt (chỉ khi chạy `WITH_RVIZ=1`)

Mở trình duyệt tới:

```
http://localhost:6080/vnc.html
```

Bấm **Connect** — màn hình desktop ảo hiện ra với:
- Cửa sổ **RViz** ở giữa, hiển thị cánh tay UR5e và các điểm đánh dấu tên
  nút ("OK", "Cai dat", "Canh bao", [HOME], [BACK]).
- Cửa sổ **"MHU Screen"** được ghim cố định ở **góc trên-phải** màn hình —
  đây là giao diện MHU giả lập (popup cảnh báo, menu Cài đặt...), tự đổi
  nội dung theo đúng trạng thái thật khi robot thao tác.

### B.8. Chạy kịch bản

Mở một cửa sổ PowerShell **khác** (không đóng container), nhớ `-u ubuntu`:

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_ack.yaml"
```

Nếu terminal in ra các dòng `[feedback] LOCATING/APPROACHING/TOUCHING/VERIFYING`
rồi kết thúc bằng `Kich ban KET THUC: SUCCESS` — vậy là **đã chạy đúng**. Nếu
có mở RViz (bước B.7), bạn sẽ thấy UR5e di chuyển tới từng điểm đồng thời
"MHU Screen" đổi nội dung theo từng bước.

Kịch bản lỗi cố ý (minh hoạ cơ chế dừng khi 1 skill FAILED):

```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && source /home/ubuntu/ros2_ws/install/setup.bash && ros2 run mhu_skills scenario_runner_node --ros-args -p scenario_file:=warn_popup_fail_demo.yaml"
```

### B.9. Dừng lại

```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
docker compose stop
```

`docker compose stop` giữ nguyên container (lần sau `docker compose up -d`
chạy lại ngay, không cần build lại workspace ở bước B.5). Chỉ dùng
`docker compose down` khi muốn xoá hẳn container — lần sau cần làm lại
bước B.5.

Chi tiết kiến trúc, ánh xạ file ↔ báo cáo, và các sự cố từng gặp khi dựng
bản này: xem [ros2_sim/README_ROS2.md](ros2_sim/README_ROS2.md).

---

## Xử lý sự cố

### `no configuration file provided: not found`
Đang đứng sai thư mục — lệnh `docker compose` cần chạy trong `ros2_sim`:
```powershell
cd C:\Users\tminh\Workspace\demo_robot_testing\ros2_sim
```
rồi chạy lại lệnh `docker compose ...`.

### "docker: command not found" hoặc Docker Desktop không mở được
Mở/khởi động lại Docker Desktop, đợi hoàn tất (biểu tượng cá voi ở khay hệ
thống không còn animation) rồi thử lại `docker info`.

### Chạy scenario báo thiếu package/lệnh, hoặc báo lỗi không tìm thấy file kịch bản mới
Workspace trong container chưa được build hoặc đang build cũ (thiếu file
mới thêm vào `scenarios/`). Build lại (xem bước B.5):
```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && cd /home/ubuntu/ros2_ws && rm -rf build install log && colcon build --symlink-install"
```

### RViz không hiện (báo lỗi Qt/display trong log)
Chỉ xảy ra khi chạy với `WITH_RVIZ=1`. `start_stack.sh` đã tự set
`DISPLAY=:1`; nếu vẫn lỗi, khởi động lại toàn bộ bằng
`docker compose down && docker compose build && docker compose up -d` rồi
làm lại từ B.5.

### Cửa sổ "MHU Screen" không hiện trong desktop ảo
RViz hiển thị kiểu "Image" luôn mở ra **một cửa sổ riêng**, không nhúng vào
khung 3D chính — rất dễ bị trôi mất ngoài vùng nhìn thấy. `start_stack.sh`
(khi chạy `WITH_RVIZ=1`) tự dùng `xdotool` ghim cửa sổ này vào góc
trên-phải (toạ độ 1420,20, kích thước 480x320) ngay khi nó xuất hiện. Nếu
log khởi động KHÔNG có dòng "da ghim cua so 'MHU Screen'...", kiểm tra:
```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "export DISPLAY=:1; export XAUTHORITY=/home/ubuntu/.Xauthority; xdotool search --name '' getwindowname %@"
```
và gửi kết quả để xác định đúng tên cửa sổ thật (có thể khác "MHU Screen").
Nếu panel "Displays" trong RViz không có mục "MHU Screen" nào cả, nghĩa là
image Docker đang dùng cũ (build từ trước khi tính năng này được thêm) —
chạy lại `docker compose build` (bước B.3).

### Chạy `scenario_runner_node` xong không thấy gì / treo (không có phản hồi, không báo lỗi)
**Nguyên nhân hầu hết là do quên `-u ubuntu`.** Nếu lệnh của bạn KHÔNG có
`-u ubuntu` (mặc định thành `root`) trong khi các skill server chạy bằng
`ubuntu`, Fast-DDS (cơ chế giao tiếp ngầm của ROS 2) sẽ treo im lặng. Sửa:
1. Kiểm tra lại đúng nguyên văn lệnh có `-u ubuntu` chưa (so với bước B.8).
2. Dừng tiến trình đang treo và dọn rác `/dev/shm` từ lần chạy sai user:
   ```powershell
   docker exec mhu_ros2_sim bash -lc "pkill -9 -f scenario_runner_node; sudo find /dev/shm -maxdepth 1 -user root -delete"
   ```
3. Chạy lại đúng lệnh có `-u ubuntu` ở bước B.8.

### Kịch bản lúc SUCCESS lúc FAILED (`SCREEN_NOT_CHANGED`) dù không đổi gì, log có dòng "There may be more than one action server"
**Đang có 2 tiến trình trùng nhau** (ví dụ `tap_element_server` chạy 2 bản
cùng lúc) do `start_stack.sh` bị chạy nhiều hơn 1 lần mà chưa tắt sạch lần
trước. Hai bản sao cùng tranh giành điều khiển robot, kết quả ngẫu nhiên
tuỳ bản nào "thắng". Cách sửa — khởi động lại sạch hoàn toàn từ container:
```powershell
docker compose down
docker compose up -d
docker exec -u ubuntu mhu_ros2_sim bash -lc "source /opt/ros/humble/setup.bash && cd /home/ubuntu/ros2_ws && rm -rf build install log && colcon build --symlink-install"
docker exec -d -u ubuntu mhu_ros2_sim bash -lc "WITH_RVIZ=1 bash /home/ubuntu/ros2_ws/src/mhu_skills/scripts/start_stack.sh > /tmp/start_stack_stdout.log 2>&1"
```
Sau đó kiểm tra đúng 1 tiến trình mỗi loại trước khi chạy kịch bản:
```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "ps aux | grep -E 'mock_mhu_node|tap_element_server|press_hardkey_server|move_group' | grep -v grep"
```
Phải ra đúng **4 dòng**. Quy tắc để tránh lặp lại: chỉ chạy `start_stack.sh`
**một lần** sau mỗi lần container khởi động; nếu cần khởi động lại, luôn
`docker compose down && up` trước, không chạy đè `start_stack.sh` lần nữa.

### `mhu/trigger_warning khong san sang` (hoặc lỗi "service not ready" tương tự)
Stack ROS 2 chưa được khởi động trong phiên này (thường do mới mở lại máy/
Docker Desktop). Kiểm tra có tiến trình nào đang chạy chưa, rồi làm lại từ
bước B.6 nếu trống:
```powershell
docker exec -u ubuntu mhu_ros2_sim bash -lc "ps aux | grep -E 'mock_mhu_node|tap_element_server|press_hardkey_server|move_group' | grep -v grep"
```

### `python` mở Microsoft Store thay vì chạy
Dùng `py` thay cho `python` trong mọi lệnh ở Phần A.
