"""
screen_render - ve giao dien man hinh MHU gia lap thanh anh bitmap, dai dien
cho moi truong "man hinh du phong" o buoc 6 (muc 8.6 bao cao): "may tinh
bang hoac man hinh cam ung hien thi giao dien giong MHU". Anh nay duoc
mock_mhu_node phat len topic /mhu_screen moi khi trang thai doi, de xem
truc tiep trong RViz cung luc voi robot di chuyen.

Day chi la hinh ve minh hoa (khong phai giao dien MHU that), nhung noi
dung LUON dung voi trang thai thuc cua mock_mhu_node -- khong phai anh
tinh. Vi tri cac nut tren anh khong lien quan toi toa do robot trong
button_poses.yaml (hai thu doc lap, giong he thong that: man hinh va
robot la hai thanh phan tach biet - muc 7).
"""

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 480, 300
BG = (24, 28, 34)
FG = (235, 235, 235)
ACCENT = (64, 140, 255)
WARN = (210, 60, 50)
DIM = (120, 128, 140)


def _font(size):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        return ImageFont.load_default()


_F_BIG = _font(20)
_F_MED = _font(16)
_F_SMALL = _font(13)


def _header(draw, title):
    draw.rectangle([0, 0, WIDTH, 36], fill=(16, 18, 22))
    draw.text((12, 8), title, font=_F_MED, fill=FG)
    draw.line([0, 36, WIDTH, 36], fill=(50, 54, 60), width=1)


def _button(draw, rect, label, fill=ACCENT):
    draw.rounded_rectangle(rect, radius=8, fill=fill)
    bbox = draw.textbbox((0, 0), label, font=_F_MED)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    cx = (rect[0] + rect[2]) / 2
    cy = (rect[1] + rect[3]) / 2
    draw.text((cx - w / 2, cy - h / 2 - bbox[1]), label, font=_F_MED, fill=(255, 255, 255))


def render_screen(popup: str, page: str, notification_history: list) -> Image.Image:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    if page == "home":
        _header(draw, "MHU - Man hinh chinh")
        draw.text((16, 60), "Khong co canh bao", font=_F_SMALL, fill=DIM)
        _button(draw, [16, HEIGHT - 60, 160, HEIGHT - 20], "Cai dat")
    elif page == "settings":
        _header(draw, "Cai dat")
        draw.text((16, 50), "> Canh bao", font=_F_MED, fill=FG)
        _button(draw, [16, HEIGHT - 60, 160, HEIGHT - 20], "Canh bao")
        draw.text((16, HEIGHT - 80), "[BACK] de quay lai", font=_F_SMALL, fill=DIM)
    elif page == "canh_bao_detail":
        _header(draw, "Cai dat > Canh bao")
        draw.text((16, 50), "Am thanh canh bao: Bat", font=_F_SMALL, fill=FG)
        draw.text((16, 72), "Do rung: Vua", font=_F_SMALL, fill=FG)
        draw.text((16, HEIGHT - 30), "[BACK] de quay lai", font=_F_SMALL, fill=DIM)
    elif page == "notifications":
        _header(draw, "Trung tam thong bao")
        y = 50
        if notification_history:
            for code in notification_history[-4:]:
                draw.text((16, y), f"- {code}", font=_F_SMALL, fill=FG)
                y += 22
        else:
            draw.text((16, y), "(trong)", font=_F_SMALL, fill=DIM)
        draw.text((16, HEIGHT - 30), "[BACK] / [HOME] de quay lai", font=_F_SMALL, fill=DIM)
    else:
        _header(draw, f"MHU - {page}")

    if popup:
        box = [60, 90, WIDTH - 60, 210]
        draw.rounded_rectangle(box, radius=10, fill=(38, 40, 46), outline=WARN, width=2)
        draw.text((box[0] + 14, box[1] + 14), "CANH BAO", font=_F_BIG, fill=WARN)
        draw.text((box[0] + 14, box[1] + 44), popup, font=_F_MED, fill=FG)
        _button(draw, [box[0] + 14, box[3] - 40, box[0] + 110, box[3] - 12], "OK")

    return img


def image_to_rgb_bytes(img: Image.Image) -> bytes:
    return img.convert("RGB").tobytes()
