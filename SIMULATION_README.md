# Mô phỏng kiến trúc Skill cho Humanoid Test Operator (bench MHU)

Bản mô phỏng thuần Python, bám theo đúng kiến trúc 4 lớp và quy trình 8 bước
trong `data/Bao_cao_Kien_truc_Testing_Skill_Humanoid_Robot_v4_bench_MHU.docx`.
Không cần ROS 2 / MoveIt 2 / phần cứng thật — dùng cho môi trường **"Mô
phỏng"** ở Bước 6 (mục 8.6) của quy trình.

Cũng có bản dùng **ROS 2 + MoveIt 2 thật** (điều khiển một UR5e mô phỏng
qua MoveIt 2, xem trực tiếp trong RViz) ở [`ros2_sim/README_ROS2.md`](ros2_sim/README_ROS2.md)
— gần hơn với đường đi lên robot thật (mục 8.5), đổi giá được `use_mock_hardware`
để chạy trên robot thật mà không sửa code skill. Bản này nặng hơn (cần Docker,
build ~10-15 phút) và có thể nhạy với tài nguyên máy; bản Python ở đây luôn
chạy ổn định, phù hợp làm demo chính cho báo cáo.

## Cấu trúc thư mục ↔ kiến trúc báo cáo

| Thư mục / file | Tương ứng trong báo cáo |
|---|---|
| `skill_sim/scenario_runner/runner.py` | **Lớp 1 – Scenario Runner** (mục 7): đọc kịch bản, gọi lần lượt từng skill, ghi log thời điểm, dừng khi lỗi |
| `skill_sim/registry.yaml`, `skill_sim/core/registry.py` | **Lớp 2 – Skill Layer / Skill Registry** (mục 8.7): danh sách skill đã `released`, kịch bản chỉ được gọi skill có trong Registry |
| `skill_sim/skills/<tên_skill>/skill.yaml` | Phiếu định nghĩa skill (mục 8.2) |
| `skill_sim/skills/<tên_skill>/executor.py` | Logic thực hiện skill, kế thừa `BaseSkill` |
| `skill_sim/core/base_skill.py` | Interface chuẩn 4 phương thức `execute / cancel / feedback / result` (mục 6.3) |
| `skill_sim/execution_layer/virtual_mhu.py` | **Lớp 3 + 4 (mô phỏng)**: màn hình MHU ảo + "tay robot" ảo — thay cho camera/OCR/MoveIt 2/ros2_control thật |
| `skill_sim/scenarios/*.yaml` | Kịch bản kiểm thử (mục 8.8), ví dụ: xử lý popup cảnh báo |

Nguyên tắc **WHAT vs HOW** (mục 7) được giữ đúng: `runner.py` chỉ biết gọi
`skill.execute(**args)` qua Registry, không biết bên trong `TapElement` hay
`PressHardKey` làm gì — nên thêm skill mới không phải sửa runner.

## Cài đặt

Cần Python 3.10+ và thư viện `PyYAML`:

```bash
pip install -r requirements.txt
```

## Chạy demo

```bash
# Kịch bản thành công: popup cảnh báo -> chạm OK -> vào Cài đặt -> nhấn HOME
python run_demo.py

# Kịch bản cố ý lỗi (không có cảnh báo nào được kích hoạt trước)
# để xem cơ chế "dừng kịch bản khi 1 skill FAILED" (mục 11)
python run_demo.py --fail-demo
```

Log in ra gồm: danh sách skill trong Registry, các bước `feedback()` của từng
skill (`LOCATING → APPROACHING → TOUCHING → VERIFYING`), kết quả
`SUCCESS/FAILED` kèm lý do, và bảng log thời điểm từng bước ở cuối — tương tự
mô tả "ghi log thời điểm từng thao tác để đối chiếu với log của bench" (mục 8.8).

## Tự tay "thêm một skill mới" — đúng quy trình 8 bước

Để chứng minh tiêu chí thành công của kiến trúc ("thêm skill mới không phải
sửa Scenario Runner hay các skill đã có" — mục 9), bạn có thể tự thêm một
skill thứ ba, ví dụ `WaitForElement` (chờ phần tử xuất hiện, mục 5):

1. **Bước 1–2 (phân tích + phiếu định nghĩa):** tạo
   `skill_sim/skills/wait_for_element/skill.yaml` với `target`, `timeout_s`.
2. **Bước 3–4 (chọn cài đặt + gói phần mềm):** tạo
   `skill_sim/skills/wait_for_element/executor.py`, kế thừa `BaseSkill`,
   trong `execute()` gọi lặp `self.execution_layer.find_element(target)` cho
   đến khi thấy hoặc hết `timeout_s`.
3. **Bước 5–6 (kết nối + kiểm chứng):** không cần sửa `virtual_mhu.py` vì đã
   có sẵn `find_element()`; chạy thử độc lập bằng một script nhỏ gọi thẳng
   `WaitForElementExecutor(...).execute(...)`.
4. **Bước 7 (đăng ký):** thêm 1 entry vào `skill_sim/registry.yaml`.
5. **Bước 8 (dùng trong kịch bản):** thêm bước
   `- skill: wait_for_element` vào file `.yaml` trong `skill_sim/scenarios/`.

Không có bước nào ở trên đụng tới `runner.py`, `base_skill.py`,
`tap_element/executor.py` hay `press_hardkey/executor.py` — đúng như báo cáo
kỳ vọng ở mục 13 ("Mức thay đổi mã lõi... mục tiêu: 0").

## Giới hạn của bản mô phỏng (so với hệ thống thật)

- `VirtualMHU` thay thế camera + OCR + MoveIt 2 + ros2_control bằng logic
  Python đơn giản (mục 7, 8.5) — chỉ để kiểm chứng **logic skill và Scenario
  Runner**, đúng vai trò môi trường "Mô phỏng" ở bước 6.
- Trước khi chạy trên bench thật, theo mục 8.6 vẫn cần qua **màn hình dự
  phòng** rồi mới đến **bench thật** với người giám sát và nút dừng khẩn cấp.
- Đã có skill `Swipe`; chưa cài đặt các skill cử chỉ còn lại (`ScrollTo`,
  `DragSlider`, `LongPress`) — có thể thêm theo đúng quy trình ở trên.
- Việc nhận biết màn hình hiện là logic cố định, chưa dùng camera hay model AI.
  Các thao tác phức tạp hơn (nhận diện phần tử bằng OCR/vision, xử lý tình
  huống bất ngờ) sẽ cần model AI — đang trong giai đoạn nghiên cứu.

## Bản mô phỏng robot humanoid (Unitree G1, MuJoCo)

Thay `VirtualMHU` bằng `HumanoidMHU` ([humanoid_sim/](humanoid_sim/)): một robot
humanoid **Unitree G1** (mô hình từ MuJoCo Menagerie) đứng trước bench có màn
hình MHU và phím cứng HOME/BACK, chạy lại đúng kịch bản qua Skill Layer. Skill và
Scenario Runner **không sửa dòng nào**.

```bash
pip install -r requirements-humanoid.txt
python run_humanoid_demo.py                         # ra video humanoid_sim/output/humanoid_demo.mp4 (~3 phút)
python run_humanoid_demo.py --speed 3               # chạy nhanh hơn để xem thử
python run_humanoid_demo.py --screen-distance 0.85  # màn hình quá xa -> robot không với tới -> skill FAILED
```

Lần chạy đầu tự tải mô hình G1 (~38MB, cần git và mạng; không commit vào repo).

Cách hoạt động: camera đầu robot "nhìn" màn hình, tìm phần tử (vị trí lấy từ bảng
bố cục giao diện) -> đổi sang toạ độ 3D -> giải IK cánh tay phải -> đầu chạm
(stylus dẫn điện giả lập gắn ở cổ tay) chạm/vuốt/nhấn phím -> MHU ảo ghi nhận.

### Đi bộ qua dải đường có chướng ngại vật

```bash
python run_humanoid_demo.py --course          # skill navigate_to đưa robot tới bench, rồi chạy kịch bản (~7 phút dựng video)
python run_humanoid_demo.py --course --speed 3
python run_humanoid_demo.py --blocked         # dải đường bị chặn kín -> NavigateTo FAILED (NO_PATH), kịch bản dừng sớm
```

Đi bộ được đóng gói thành skill **`NavigateTo`** theo đúng quy trình 8 bước: phiếu
[skill.yaml](skill_sim/skills/navigate_to/skill.yaml), [executor.py](skill_sim/skills/navigate_to/executor.py),
1 entry trong `registry.yaml`, và bước đầu của kịch bản [humanoid_course.yaml](skill_sim/scenarios/humanoid_course.yaml)
(`- skill: navigate_to` với `target: "bench"`). Không sửa Scenario Runner hay các skill cũ. Skill chỉ
gọi 3 hàm của Execution Layer (`plan_route / walk_to / at_location`); bản Python thuần
(`run_demo.py --scenario humanoid_course.yaml`) chạy được với bản giả lập tối giản, còn
`HumanoidMHU` mới thực sự lập đường và đi bộ. Lỗi `NO_PATH` khi không có đường, `NOT_AT_TARGET`
khi tới nơi mà vị trí không đúng.

Robot bắt đầu ở đầu một dải đường 8 m x 2,4 m có 4 chướng ngại vật xen kẽ (nón và
thùng hàng, định nghĩa trong [humanoid_sim/navigation.py](humanoid_sim/navigation.py)):

1. **Lập đường:** lưới chiếm dụng 5 cm, phồng vật cản theo bán kính robot 0,30 m, A*
   tìm đường, rút gọn bằng line-of-sight, làm mượt bằng Chaikin, rồi kiểm tra lại không
   chạm vật cản và không ra khỏi dải đường. Kết quả mặc định: đường 7,4 m, cách vật cản
   ≥ 0,30 m, đi ngoằn ngoèo (slalom).
2. **Dáng đi** ([humanoid_sim/gait.py](humanoid_sim/gait.py)): điểm đặt chân luân phiên dọc
   theo đường, chân nhấc lên theo nửa sin, thân đi theo trung điểm hai chân rồi làm mượt,
   tay vung ngược chân. IK hai chân (6 khớp mỗi chân) làm bàn chân bám đúng điểm đặt.
3. Tới đúng vị trí trước bench thì skill báo `at_target`, kịch bản chạy tiếp các skill thao tác như bản đứng yên.

Video có bản đồ nhìn từ trên xuống (đường lập, vật cản, vị trí và hướng robot), số bước,
quãng đường còn lại và khoảng cách tới vật cản gần nhất.

**Các bản đồ khó hơn** ([humanoid_sim/courses.py](humanoid_sim/courses.py), chọn bằng `--map`; bản đồ mặc định không đổi):

| `--map` | Mô tả | Kết quả lập đường |
|---|---|---|
| `dense` | 8 vật cản dày, xen kẽ sát nhau | 7,1 m |
| `narrow_gate` | 3 cổng hẹp (khe ~0,9 m) lệch hai phía, phải rẽ gấp | 8,1 m |
| `serpentine` | 3 bức tường luân phiên chừa lối ở hai đầu, đường rắn rí | 8,5 m |
| `blocked` | chặn kín dải đường | không có đường, `NavigateTo` báo `NO_PATH` |

```bash
python run_humanoid_demo.py --map serpentine --speed 3
```
**Giới hạn của phần đi bộ:** đây là hoạt hình động học, **chưa phải điều khiển đi bộ
thật**: không có cân bằng, ZMP, ma sát hay va chạm vật lý. Bản đồ và vật cản được biết
trước, robot không tự phát hiện vật cản bằng camera hay model AI. Đi bộ ổn định thật cần
một policy locomotion (thường học tăng cường) hoặc bộ điều khiển toàn thân, đây là phần
nghiên cứu tiếp theo.

**Giới hạn:** chuyển động là động học (thân cố định, không mô phỏng cân bằng,
lực chạm hay độ rung); đầu stylus là chi tiết ảo thêm vào, G1 gốc không có.
Việc nhận diện màn hình vẫn là logic cố định, chưa dùng model AI. Kết quả này
chứng minh tầm với và hình học chạm của cánh tay G1, chưa chứng minh độ chính
xác trên robot thật.

## Đề xuất robot (Lớp 4 – Robot Hardware)

Báo cáo định hướng dùng **humanoid robot** làm người vận hành, nhưng chưa chọn
dòng robot cụ thể. Bài toán (chạm/vuốt màn hình MHU cố định trên bench, nhấn
phím cứng) chỉ cần **hai tay có độ lặp lại tốt, không cần đi lại**. Nhờ tách
WHAT/HOW (mục 7), đổi robot chỉ cần đổi Execution Layer và `ros2_control`,
không sửa skill hay kịch bản.

| Giai đoạn | Robot đề xuất | Lý do |
|---|---|---|
| **Chính (bám báo cáo)** | **Unitree G1 (bản EDU)**, tuỳ chọn tay khéo léo Dex3-1 | Humanoid giá thấp nhất trong nhóm có tay thao tác, có SDK và hỗ trợ ROS 2, phù hợp nghiên cứu |
| Dự phòng cao cấp | Fourier GR-1, UBTech Walker S | Tay/thân tốt hơn nhưng đắt, chu kỳ giao hàng và hỗ trợ khó hơn |
| **Đối chứng độ chính xác** | Cobot 6 trục: **UR5e** (đã dùng trong `ros2_sim/`), Franka Research 3, UFactory xArm 6 | Độ lặp lại ~±0,03–0,1 mm, tích hợp MoveIt 2 sẵn; tốt để làm "chuẩn" so với humanoid |

Khuyến nghị: dùng **cobot (UR5e) làm baseline** để kiểm chứng kiến trúc skill
và hiệu chuẩn màn hình–robot, song song thử trên **humanoid (G1)** để đánh giá
độ chính xác chạm thực tế. Cánh tay humanoid thường kém chính xác hơn cobot, nên
cần đo độ lặp lại trước khi cam kết. (Thông số trên là ước lượng tham khảo,
cần xác nhận lại với nhà cung cấp trước khi mua.)

### Có cần làm phần cơ khí không?

Không cần chế tạo lại robot, nhưng **cần một số chi tiết cơ khí phụ trợ**:

- **Đầu chạm dẫn điện** (đầu ngón tay phủ silicone/xốp dẫn điện, hoặc stylus
  điện dung) — màn hình MHU là cảm ứng điện dung, ngón tay robot thường không
  nhận cảm ứng.
- **Giới hạn lực chạm / độ đàn hồi** ở đầu chạm (lò xo hoặc đệm), tránh làm
  hỏng màn hình (mục 8.5, 11).
- **Giá cố định** MHU/bench so với robot và **giá gắn camera** quan sát MHU, để
  hiệu chuẩn màn hình–robot ổn định.
- **Nút dừng khẩn cấp** và rào an toàn quanh bench (mục 8.6).
- Với humanoid: có thể cần **cố định thân** (giá đỡ/treo) khi không cần đi lại,
  và có thể cần thiết kế đầu ngón tay đủ nhỏ để nhấn đúng phím cứng.

