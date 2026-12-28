import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

TEX_DIR = "/home/antigravity/k1300r-3d/textures"
os.makedirs(TEX_DIR, exist_ok=True)

def load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def make_carbon_twill(size=1024):
    """Seamless 2x2 twill carbon fiber albedo, normal, roughness."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cell = 16.0  # pixels per fiber tow
    u = x / cell
    v = y / cell
    iu = np.floor(u).astype(np.int32)
    iv = np.floor(v).astype(np.int32)
    fu = u - iu
    fv = v - iv

    # 2x2 twill pattern: ((iu + iv) % 4) < 2 -> warp (horizontal), else weft (vertical)
    warp = ((iu + iv) % 4) < 2

    # Smooth curved profile across fiber tow
    prof_u = np.sin(fu * np.pi)
    prof_v = np.sin(fv * np.pi)
    # Fine micro-strands along tow
    strand_u = 0.92 + 0.08 * np.sin(fv * np.pi * 6.0)
    strand_v = 0.92 + 0.08 * np.sin(fu * np.pi * 6.0)

    height = np.where(warp, prof_v * (0.65 + 0.35 * prof_u) * strand_u,
                            prof_u * (0.65 + 0.35 * prof_v) * strand_v)

    # Anisotropic sheen contrast between warp and weft tows
    albedo_val = np.where(warp, 22 + 38 * height, 14 + 26 * height)
    albedo = np.stack([albedo_val * 0.96, albedo_val * 0.98, albedo_val * 1.02], axis=-1)
    albedo = np.clip(albedo, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(f"{TEX_DIR}/carbon_twill_color.png")

    # Normal map from height gradient
    gx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    gy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    strength = 3.2
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    norm = np.sqrt(nx*nx + ny*ny + nz*nz)
    n_rgb = np.stack([(nx/norm*0.5 + 0.5)*255, (ny/norm*0.5 + 0.5)*255, (nz/norm*0.5 + 0.5)*255], axis=-1)
    Image.fromarray(np.clip(n_rgb, 0, 255).astype(np.uint8), "RGB").save(f"{TEX_DIR}/carbon_twill_normal.png")

    # Roughness: glossy clearcoat over weave troughs
    rough = np.where(warp, 0.18 + 0.14*(1.0-height), 0.24 + 0.16*(1.0-height))
    Image.fromarray(np.clip(rough*255, 0, 255).astype(np.uint8), "L").save(f"{TEX_DIR}/carbon_twill_rough.png")

def make_license_plate():
    """Taiwan heavy motorcycle red plate reading K1300R."""
    W, H = 1024, 580
    img = Image.new("RGB", (W, H), (196, 30, 30))
    d = ImageDraw.Draw(img)
    # Subtle metallic vertical gradient
    arr = np.array(img, dtype=np.float32)
    grad = np.linspace(1.06, 0.92, H)[:, None, None]
    arr = np.clip(arr * grad, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)

    # Embossed outer white/silver bevel border
    d.rounded_rectangle([18, 18, W-18, H-18], radius=36, outline=(245, 245, 245), width=14)
    d.rounded_rectangle([32, 32, W-32, H-32], radius=26, outline=(145, 20, 20), width=4)

    # 4 mounting bolt holes (silver hex heads)
    for bx, by in [(175, 76), (W-175, 76), (175, H-76), (W-175, H-76)]:
        d.ellipse([bx-22, by-22, bx+22, by+22], fill=(210, 214, 218), outline=(90, 95, 100), width=4)
        d.ellipse([bx-10, by-10, bx+10, by+10], fill=(150, 155, 160))

    # Crisp bold white K1300R text
    font = load_font(225, bold=True)
    text = "K1300R"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (W - tw) // 2 - bbox[0]
    ty = (H - th) // 2 - bbox[1] + 6
    # Subtle drop shadow for embossed feel
    d.text((tx+5, ty+6), text, font=font, fill=(120, 16, 16))
    d.text((tx, ty), text, font=font, fill=(248, 248, 250))
    img.save(f"{TEX_DIR}/plate_k1300r.png")

def draw_bmw_roundel(draw, cx, cy, r):
    draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(200, 206, 212), outline=(80, 85, 90), width=max(2, r//22))
    r2 = int(r * 0.91)
    draw.ellipse([cx-r2, cy-r2, cx+r2, cy+r2], fill=(16, 18, 20))
    r3 = int(r * 0.63)
    draw.ellipse([cx-r3, cy-r3, cx+r3, cy+r3], fill=(244, 246, 248), outline=(180, 186, 192), width=max(2, r//30))
    # Blue quadrants (top-left and bottom-right)
    draw.pieslice([cx-r3, cy-r3, cx+r3, cy+r3], start=180, end=270, fill=(12, 108, 198))
    draw.pieslice([cx-r3, cy-r3, cx+r3, cy+r3], start=0, end=90, fill=(12, 108, 198))
    # Crosshair lines
    draw.line([cx-r3, cy, cx+r3, cy], fill=(180, 186, 192), width=max(2, r//35))
    draw.line([cx, cy-r3, cx, cy+r3], fill=(180, 186, 192), width=max(2, r//35))
    # Small BMW letters on black ring
    f = load_font(max(12, int(r * 0.22)), bold=True)
    for txt, ang in [("B", -132), ("M", -90), ("W", -48)]:
        rad = math.radians(ang)
        lx = cx + int(math.cos(rad) * r * 0.77)
        ly = cy + int(math.sin(rad) * r * 0.77)
        bb = draw.textbbox((0, 0), txt, font=f)
        draw.text((lx - (bb[2]-bb[0])//2, ly - (bb[3]-bb[1])//2 - 2), txt, font=f, fill=(235, 238, 242))

def make_bmw_roundel_file():
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    draw_bmw_roundel(d, S//2, S//2, 235)
    img.save(f"{TEX_DIR}/bmw_roundel.png")

def make_side_fairing():
    """Matte dark grey side panel with BMW roundel, K1300R white decal, and 4 dimples."""
    W, H = 1024, 512
    img = Image.new("RGB", (W, H), (54, 58, 62))
    # Fine matte grain
    rng = np.random.default_rng(7)
    arr = np.array(img, dtype=np.int16) + rng.integers(-3, 4, size=(H, W, 3))
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    # Embossed dimples on rear half (like real K1300R fairing)
    for dx, dy in [(230, 180), (265, 230), (300, 280), (205, 250)]:
        d.ellipse([dx-16, dy-16, dx+16, dy+16], fill=(42, 46, 50), outline=(72, 76, 80), width=3)

    # BMW roundel
    draw_bmw_roundel(d, 695, 165, 92)

    # K1300R bold white graphic
    font = load_font(84, bold=True)
    d.text((535, 285), "K1300R", font=font, fill=(242, 244, 246))
    img.save(f"{TEX_DIR}/side_fairing_k1300r.png")

def make_twobrothers_exhaust():
    """Brushed titanium/stainless cylinder texture with Two Brothers Racing badge."""
    W, H = 1024, 512
    rng = np.random.default_rng(11)
    base = np.full((H, W, 3), [176, 170, 160], dtype=np.float32)
    # Longitudinal brush streaks
    streaks = rng.normal(0, 8, size=(H, 1, 1))
    fine = rng.normal(0, 3, size=(H, W, 1))
    arr = np.clip(base + streaks + fine, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)

    # Riveted stainless end bands
    d.rectangle([0, 0, 42, H], fill=(155, 152, 148), outline=(95, 92, 88), width=3)
    d.rectangle([W-42, 0, W, H], fill=(155, 152, 148), outline=(95, 92, 88), width=3)
    for ry in range(32, H, 64):
        for rx in (21, W-21):
            d.ellipse([rx-7, ry-7, rx+7, ry+7], fill=(210, 212, 214), outline=(75, 75, 75), width=2)

    # Two Brothers Racing badge (yellow/black/silver emblem near rear end)
    bx1, by1, bx2, by2 = 620, 195, 910, 285
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=16, fill=(24, 24, 26), outline=(228, 228, 232), width=5)
    d.rounded_rectangle([bx1+8, by1+8, bx1+72, by2-8], radius=8, fill=(215, 218, 222))
    # Stylized '2' mark
    f_num = load_font(44, bold=True)
    d.text((bx1+22, by1+18), "2B", font=f_num, fill=(220, 175, 18))
    f_tbr = load_font(28, bold=True)
    f_sub = load_font(20, bold=True)
    d.text((bx1+82, by1+16), "Two Brothers", font=f_tbr, fill=(246, 204, 38))
    d.text((bx1+115, by1+50), "Racing", font=f_sub, fill=(245, 245, 245))
    img.save(f"{TEX_DIR}/twobrothers_exhaust.png")

def make_oil_cooler_guard():
    """Silver brushed aluminum oil cooler guard with diagonal chevron slots."""
    W, H = 1024, 420
    img = Image.new("RGBA", (W, H), (212, 216, 220, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, W-12, H-12], radius=28, fill=(208, 212, 218, 255), outline=(140, 145, 150, 255), width=10)
    # Left & right chevron diagonal ventilation slots (dark recesses)
    for i in range(9):
        ox = 70 + i * 44
        # Left side slashes (\)
        d.line([(ox, 55), (ox + 95, H - 55)], fill=(18, 20, 22, 255), width=22)
        # Right side slashes (/)
        rx = W - 70 - i * 44
        d.line([(rx, 55), (rx - 95, H - 55)], fill=(18, 20, 22, 255), width=22)
    img.save(f"{TEX_DIR}/oil_cooler_guard.png")

def make_brake_rotor():
    """Cross-drilled floating brake rotor texture."""
    S = 1024
    cx = cy = S // 2
    y, x = np.mgrid[0:S, 0:S].astype(np.float32) - cx
    r = np.sqrt(x*x + y*y)
    ang = np.arctan2(y, x)

    # Radial brushed steel rings
    ring_noise = np.sin(r * 1.8) * 10 + np.sin(r * 5.2) * 5
    base = np.full((S, S, 3), 188, dtype=np.float32) + ring_noise[:, :, None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)

    # Outer dark border outside rotor
    # Inner carrier dark grey
    d.ellipse([cx-315, cy-315, cx+315, cy+315], fill=(48, 52, 56))
    # Floating bobbins (10 silver-gold buttons)
    for i in range(10):
        a = i * 2 * math.pi / 10
        bx = cx + int(math.cos(a) * 320)
        by = cy + int(math.sin(a) * 320)
        d.ellipse([bx-22, by-22, bx+22, by+22], fill=(165, 158, 138), outline=(35, 38, 40), width=4)
        d.ellipse([bx-10, by-10, bx+10, by+10], fill=(70, 72, 76))

    # Cross-drilled rotor holes (3 staggered rings of 30 holes)
    for ring_idx, rad in enumerate([370, 415, 460]):
        for i in range(30):
            a = (i + ring_idx * 0.33) * 2 * math.pi / 30
            hx = cx + int(math.cos(a) * rad)
            hy = cy + int(math.sin(a) * rad)
            d.ellipse([hx-9, hy-9, hx+9, hy+9], fill=(20, 22, 24), outline=(120, 124, 128), width=2)

    img.save(f"{TEX_DIR}/brake_rotor_color.png")

def make_tire_tread():
    """Pirelli Diablo Rosso style sport tire tread bump/color."""
    W, H = 1024, 1024
    img = Image.new("RGB", (W, H), (28, 30, 32))
    d = ImageDraw.Draw(img)
    # Diagonal lightning tread sipes repeated along circumference
    for row in range(0, H, 128):
        # Left groove
        d.line([(W*0.46, row+16), (W*0.24, row+58), (W*0.14, row+96)], fill=(10, 11, 12), width=14)
        # Right groove (staggered)
        d.line([(W*0.54, row+64), (W*0.76, row+106), (W*0.86, row+144)], fill=(10, 11, 12), width=14)
        # Secondary short shoulder sipes
        d.line([(W*0.34, row+86), (W*0.18, row+118)], fill=(12, 13, 14), width=10)
        d.line([(W*0.66, row+22), (W*0.82, row+54)], fill=(12, 13, 14), width=10)
    img.save(f"{TEX_DIR}/tire_tread_color.png")

def make_wunderlich_cap():
    S = 512
    img = Image.new("RGB", (S, S), (22, 24, 26))
    d = ImageDraw.Draw(img)
    cx = cy = S // 2
    d.ellipse([30, 30, S-30, S-30], fill=(18, 20, 22), outline=(215, 218, 222), width=10)
    d.ellipse([110, 110, S-110, S-110], fill=(32, 34, 38), outline=(185, 188, 192), width=5)
    f = load_font(38, bold=True)
    d.text((135, 232), "WUNDERLICH", font=f, fill=(235, 238, 242))
    img.save(f"{TEX_DIR}/wunderlich_slider.png")

make_carbon_twill()
make_license_plate()
make_bmw_roundel_file()
make_side_fairing()
make_twobrothers_exhaust()
make_oil_cooler_guard()
make_brake_rotor()
make_tire_tread()
make_wunderlich_cap()
print("Generated textures:", sorted(os.listdir(TEX_DIR)))
