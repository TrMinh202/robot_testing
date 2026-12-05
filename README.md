# Mô phỏng Humanoid Test Operator (bench MHU)

Robot Unitree G1 trong MuJoCo đi tới bench, thao tác trên màn hình MHU theo kịch bản và xuất
video MP4. Thiết kế bám theo `data/Bao_cao_Kien_truc_Testing_Skill_Humanoid_Robot_v4_bench_MHU.docx`.

## Cài đặt và chạy

Cần Python 3.10+. Lần chạy đầu cần Git và mạng để tải mô hình G1 (~38MB).

```bash
pip install -r requirements.txt
python run_humanoid_demo.py                         # thao tác trên MHU
python run_humanoid_demo.py --course                # đi bộ tới bench rồi thao tác
python run_humanoid_demo.py --map serpentine        # bản đồ khác: dense | narrow_gate | serpentine | blocked
python run_humanoid_demo.py --blocked               # cố ý lỗi: không có đường (NO_PATH)
python run_humanoid_demo.py --screen-distance 0.85  # cố ý lỗi: màn hình ngoài tầm với
```

Thêm `--speed 3` để dựng video nhanh hơn. Video nằm trong `humanoid_sim/output/`.

Nếu không tải được mô hình (ví dụ lỗi 403), chép thư mục `unitree_g1` của MuJoCo Menagerie vào
`humanoid_sim/models/`.

## Kiến trúc

| Lớp | Vai trò | Vị trí |
|---|---|---|
| Scenario Runner | Đọc kịch bản, gọi skill, dừng khi lỗi | `skill_sim/scenario_runner/`, `skill_sim/scenarios/` |
| Skill | `tap_element`, `press_hardkey`, `swipe`, `navigate_to` | `skill_sim/skills/`, `skill_sim/registry.yaml` |
| Execution Layer | Hợp đồng các hàm robot phải có | `skill_sim/execution_layer/` |
| Robot mô phỏng | Tay, đi bộ, dựng cảnh, ghi video | `humanoid_sim/` |

Skill chỉ quyết định **làm gì**, Execution Layer quyết định **làm thế nào**. Đổi robot thì viết
lớp mới theo `execution_layer/base.py`, không sửa skill hay kịch bản.

## Robot hoạt động thế nào

- **Thao tác:** tìm phần tử trên màn hình → đổi sang toạ độ 3D → giải IK cánh tay phải → chạm, vuốt
  hoặc nhấn phím → kiểm tra màn hình đã thay đổi.
- **Đi bộ:** lập đường A* trên bản đồ biết trước → làm mượt → đặt bước chân luân phiên → giải IK hai chân.

## Thêm một skill mới

1. Tạo `skill_sim/skills/<tên>/skill.yaml` (tham số, điều kiện trước và sau).
2. Tạo `executor.py` trong cùng thư mục, kế thừa `BaseSkill`, viết `execute()`.
3. Nếu cần thao tác mới của robot: khai báo trong `base.py`, cài trong `virtual_mhu.py` và
   `humanoid_mhu.py`.
4. Thêm một mục vào `skill_sim/registry.yaml`.
5. Gọi `skill: <tên>` trong một file kịch bản, rồi chạy bằng `--scenario <file>.yaml`.

Không phải sửa Scenario Runner hay các skill đã có. Ví dụ tham khảo: `skill_sim/skills/swipe/`.

## Giới hạn

- Chỉ là chuyển động động học: chưa có cân bằng, ma sát, lực chạm.
- Chưa dùng camera thật, OCR hay model AI; vị trí phần tử và vật cản được biết trước.
- Đầu chạm (stylus) là chi tiết ảo, G1 gốc không có.
- Kết quả chưa chứng minh độ chính xác trên robot thật.
