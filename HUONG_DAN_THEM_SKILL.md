# Hướng dẫn: Thêm một skill mới vào robot (ví dụ Swipe)

Tài liệu này giải thích bằng lời văn cách một skill mới được đưa vào hệ
thống mô phỏng, dựa trên ví dụ thật đã cài đặt và chạy được: skill
**Swipe** (vuốt màn hình) trong `skill_sim/`. Đây là minh hoạ cụ thể cho
quy trình 8 bước và tiêu chí "thêm skill mới không phải sửa Scenario
Runner hay các skill đã có" ở mục 9 của báo cáo kiến trúc.

## Vì sao thêm được skill mới mà không sửa code cũ

Trước khi đi vào từng bước, cần hiểu một điểm mấu chốt: hệ thống có ba
phần tách rời nhau — **Scenario Runner** (đọc file kịch bản và gọi skill
theo tên), **Skill Registry** (danh sách skill đang có, mỗi mục trỏ tới
một module Python cụ thể), và **bản thân từng skill** (một class riêng,
không biết gì về các skill khác). Scenario Runner không bao giờ viết cứng
tên "TapElement" hay "Swipe" trong code của nó; nó chỉ đọc một chuỗi như
`skill: swipe` từ file YAML, tra chuỗi đó trong Registry, rồi dùng cơ chế
nạp module động của Python (`importlib.import_module`) để lấy đúng class
tương ứng và gọi phương thức `execute()` trên đó. Vì Scenario Runner
không hề "biết trước" Swipe tồn tại, việc thêm Swipe vào hệ thống không
đòi hỏi sửa một dòng nào trong file điều phối kịch bản
(`skill_sim/scenario_runner/runner.py`) hay trong các skill đã có từ
trước (`tap_element`, `press_hardkey`). Đây chính là cơ chế kỹ thuật đứng
sau tiêu chí "thêm skill mới không ảnh hưởng skill cũ" mà báo cáo đặt ra.

## Bước 1 — Tạo thư mục riêng cho skill

Mỗi skill sống trong một thư mục riêng dưới `skill_sim/skills/`, tách
biệt hoàn toàn với các skill khác. Với Swipe, thư mục đó là
`skill_sim/skills/swipe/`, chứa hai file: `skill.yaml` (phiếu định nghĩa)
và `executor.py` (code thực thi). Việc tách thư mục riêng cho từng skill
giúp một kỹ sư có thể thêm, sửa, hay xoá một skill mà không cần đụng vào
file của skill khác — đúng tinh thần "mỗi skill là một gói phần mềm
riêng" ở mục 8.4 của báo cáo.

## Bước 2 — Viết phiếu định nghĩa skill (skill.yaml)

Phiếu định nghĩa là bản hợp đồng giữa người viết kịch bản và người viết
code skill, mô tả skill cần tham số gì, điều kiện trước/sau ra sao. Với
Swipe, phiếu này ghi rằng skill nhận ba tham số — `direction` (hướng
vuốt), `start` (điểm bắt đầu vuốt, mặc định là mép trên màn hình) và
`distance` — và điều kiện sau chỉ đơn giản là "màn hình phải thay đổi"
(`screen_changed`), giống hệt cách TapElement được định nghĩa. Việc giữ
cùng một khuôn mẫu phiếu định nghĩa cho mọi skill giúp kỹ sư đọc hiểu một
skill mới nhanh chóng mà không cần đọc code bên trong.

## Bước 3 — Viết code thực thi (executor.py)

Đây là phần lõi: một class Python tên `SwipeExecutor`, kế thừa từ
`BaseSkill` (định nghĩa trong `skill_sim/core/base_skill.py`). Kế thừa
`BaseSkill` bắt buộc `SwipeExecutor` phải có đủ bốn phương thức chuẩn mà
báo cáo yêu cầu ở mục 6.3 — `execute()`, `cancel()`, `feedback()`,
`result()` — nhưng trong thực tế chỉ cần viết lại `execute()`, vì ba
phương thức còn lại đã được `BaseSkill` cài sẵn dùng chung cho mọi skill.
Bên trong `execute()`, đoạn code lần lượt chuyển trạng thái skill qua
`LOCATING → APPROACHING → TOUCHING → VERIFYING` (đúng bốn trạng thái nêu
ở mục 6.3), gọi xuống `execution_layer.swipe(direction, start)` để thực
sự "thao tác" trên màn hình mô phỏng, rồi so sánh ảnh chụp màn hình trước
và sau để quyết định trả về `SUCCESS` hay `FAILED`. Toàn bộ logic này chỉ
nằm trong file `executor.py` của riêng Swipe, không chạm vào file của
TapElement hay PressHardKey.

## Bước 4 — Dạy cho "màn hình ảo" biết phản ứng với thao tác mới

Vì Swipe là một *loại thao tác* mà "màn hình ảo" (`VirtualMHU` trong
`skill_sim/execution_layer/virtual_mhu.py`) chưa từng biết xử lý, cần
thêm một phương thức `swipe(direction, start)` vào class này, mô tả rằng
vuốt xuống từ mép trên sẽ mở trung tâm thông báo. Đây là bước duy nhất
đụng đến một file "dùng chung", nhưng cần nhấn mạnh: `VirtualMHU` không
phải là Scenario Runner cũng không phải là một skill — nó đóng vai trò
tương đương phần cứng/màn hình thật trong kiến trúc bốn lớp của báo cáo
(Lớp 4). Trên hệ thống thật, bước này không tồn tại, vì màn hình MHU thật
tự phản ứng khi bị chạm, không cần ai "lập trình" phản ứng đó.

## Bước 5 — Đăng ký skill vào Registry

Registry (`skill_sim/registry.yaml`) là nơi duy nhất "biết" tất cả skill
nào đang tồn tại trong hệ thống, đóng vai trò của Skill Library/Registry
ở mục 3.2 và 8.7 của báo cáo. Đăng ký Swipe chỉ là thêm bốn dòng vào cuối
file này: mã định danh (`skill.swipe`), đường dẫn module Python cần nạp
(`skill_sim.skills.swipe.executor`), tên class (`SwipeExecutor`), và
trạng thái (`released` — nghĩa là đã qua kiểm chứng, kịch bản được phép
gọi). Từ thời điểm này, bất kỳ file kịch bản nào cũng có thể gọi
`skill: swipe` mà không cần biết gì thêm về cách nó được cài đặt bên
trong.

## Bước 6 — Viết kịch bản sử dụng skill mới

Kịch bản chỉ là một file YAML liệt kê các bước theo thứ tự, gọi skill
bằng tên và tham số, giống hệt cách TapElement hay PressHardKey được gọi.
Kịch bản mới `warn_popup_history.yaml` mô phỏng lại ví dụ ở mục 6.3 của
báo cáo (rút gọn): kích hoạt cảnh báo, chạm "OK" để đóng popup, vuốt
xuống để mở trung tâm thông báo, rồi nhấn HOME để quay về màn hình chính.
Người viết kịch bản không cần biết Swipe được cài đặt bằng Python như thế
nào — họ chỉ cần biết tên skill và tham số của nó, đúng tinh thần mục 3.2:
"cho phép kỹ sư ghép skill thành kịch bản mà không phải lập trình robot".

## Bước 7 — Chạy và kiểm chứng

Chạy bằng lệnh `python run_demo.py --scenario warn_popup_history.yaml`.
Khi chạy, `run_demo.py` in ra danh sách skill hiện có trong Registry
(lúc này đã có thêm `skill.swipe v1.0 [released]`), rồi Scenario Runner
đọc file kịch bản, gọi lần lượt từng skill và ghi log thời điểm từng
bước. Kết quả thực tế khi chạy: cả ba bước (tap_element, swipe,
press_hardkey) đều trả về `SUCCESS`, và kịch bản cũ (`run_demo.py` không
tham số) vẫn chạy đúng y hệt như trước khi thêm Swipe — chứng minh bằng
thực nghiệm rằng việc thêm skill mới không làm hỏng bất kỳ skill nào đã
có từ trước.

## Áp dụng cho bản ROS 2 (ros2_sim/)

Quy trình ở bản ROS 2 thật (`ros2_sim/`) giống hệt về mặt tư duy nhưng
khác một chút về hình thức, vì ở đó mỗi skill là một ROS 2 Action Server
chạy trong tiến trình riêng thay vì một class Python được nạp động. Thêm
một skill mới ở bản ROS 2 nghĩa là: định nghĩa một `.action` mới trong
`mhu_skill_interfaces` (đóng vai trò tương đương `skill.yaml`), viết một
executor node mới gọi MoveIt 2 (tương đương `executor.py`), thêm node đó
vào file `launch/skills_bringup.launch.py` (tương đương bước "đăng ký"),
rồi gọi action đó bằng tên trong file kịch bản `.yaml` như bình thường.
Nguyên tắc cốt lõi — kịch bản chỉ biết tên skill, không biết cách cài đặt
bên trong — được giữ nguyên ở cả hai bản.
