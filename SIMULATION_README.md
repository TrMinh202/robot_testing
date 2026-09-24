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
- Chưa cài đặt các skill cử chỉ (`Swipe`, `ScrollTo`, `DragSlider`,
  `LongPress`) — có thể thêm theo đúng quy trình ở trên.
