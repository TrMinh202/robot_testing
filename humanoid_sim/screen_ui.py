"""
Giao dien MHU ao hien tren man hinh trong canh mo phong.

Mot nguon su that duy nhat cho bo cuc: cung mot bang LAYOUT vua dung de ve anh
(PIL) len man hinh 3D, vua dung de doi vi tri phan tu (px) sang toa do met tren
man hinh -> robot biet cham o dau. Tuong ung "nhan biet man hinh + hieu chuan
man hinh-robot" o Lop 3 (muc 7, 8.5).
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PX_W, PX_H = 800, 480
SCREEN_W, SCREEN_H = 0.30, 0.18          # kich thuoc vat ly man hinh (m)

# ten phan tu -> (x0, y0, x1, y1) theo px, theo tung "trang" cua MHU
LAYOUT = {
    "popup": {"OK": (320, 330, 480, 390)},
    "home": {"Cai dat": (100, 180, 300, 280)},
    "settings": {"Canh bao": (80, 150, 720, 230)},
    "canh_bao_detail": {},
    "notifications": {"WARNING_X": (60, 150, 740, 230)},
}

PAGES = list(LAYOUT)

_BG = {
    "home": (18, 28, 48),
    "settings": (30, 30, 36),
    "canh_bao_detail": (30, 30, 36),
    "notifications": (40, 34, 20),
    "popup": (18, 28, 48),
}


def px_to_screen(px: float, py: float) -> tuple[float, float]:
    """px -> (u, v) met so voi tam man hinh; u sang phai, v huong len."""
    return (px - PX_W / 2) / PX_W * SCREEN_W, (PX_H / 2 - py) / PX_H * SCREEN_H


def element_center(page: str, name: str) -> tuple[float, float] | None:
    box = LAYOUT.get(page, {}).get(name)
    if box is None:
        return None
    return px_to_screen((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)


def element_corners(page: str, name: str):
    """4 goc (u, v) cua phan tu, dung ve khung 'camera nhin thay' tren video."""
    x0, y0, x1, y1 = LAYOUT[page][name]
    return [px_to_screen(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def load_font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _button(d, box, text, fill, font):
    d.rounded_rectangle(box, radius=14, fill=fill)
    d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, fill="white", font=font, anchor="mm")


def render_page(page: str) -> Image.Image:
    img = Image.new("RGB", (PX_W, PX_H), _BG[page])
    d = ImageDraw.Draw(img)
    big, mid, small = load_font(40), load_font(30), load_font(20)
    d.rectangle((0, 0, PX_W, 36), fill=(0, 0, 0))
    d.text((16, 18), "MHU  -  bench kiem thu", fill=(200, 200, 200), font=small, anchor="lm")
    d.text((PX_W - 16, 18), "12:30", fill=(200, 200, 200), font=small, anchor="rm")

    if page in ("home", "popup"):
        d.text((PX_W / 2, 100), "Man hinh chinh", fill="white", font=big, anchor="mm")
        _button(d, LAYOUT["home"]["Cai dat"], "Cài đặt", (40, 110, 200), mid)
        for i, label in enumerate(("Radio", "Bản đồ", "Điện thoại")):
            x = 340 + i * 150
            _button(d, (x, 180, x + 130, 280), label, (60, 66, 84), small)
        if page == "popup":
            veil = Image.new("RGBA", (PX_W, PX_H), (0, 0, 0, 150))
            img = Image.alpha_composite(img.convert("RGBA"), veil)
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((150, 100, 650, 420), radius=24, fill=(250, 250, 250))
            d.text((400, 160), "CẢNH BÁO", fill=(200, 30, 30), font=big, anchor="mm")
            d.text((400, 235), "WARNING_X", fill=(40, 40, 40), font=mid, anchor="mm")
            d.text((400, 285), "Kiểm tra hệ thống", fill=(90, 90, 90), font=small, anchor="mm")
            _button(d, LAYOUT["popup"]["OK"], "OK", (30, 150, 70), mid)
            img = img.convert("RGB")
    elif page == "settings":
        d.text((PX_W / 2, 90), "Cài đặt", fill="white", font=big, anchor="mm")
        _button(d, LAYOUT["settings"]["Canh bao"], "Cảnh báo", (60, 66, 84), mid)
    elif page == "canh_bao_detail":
        d.text((PX_W / 2, 90), "Cài đặt  >  Cảnh báo", fill="white", font=mid, anchor="mm")
        d.text((PX_W / 2, 240), "Cấu hình cảnh báo", fill=(180, 180, 180), font=mid, anchor="mm")
    elif page == "notifications":
        d.text((PX_W / 2, 90), "Trung tâm thông báo", fill="white", font=big, anchor="mm")
        _button(d, LAYOUT["notifications"]["WARNING_X"], "WARNING_X", (160, 80, 20), mid)
    return img


def write_page_images(out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for page in PAGES:
        p = out_dir / f"screen_{page}.png"
        render_page(page).save(p)
        paths[page] = p
    return paths
