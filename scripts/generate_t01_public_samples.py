"""포털의 공개 생성 규칙으로 장면 후보와 자산 매니페스트를 만든다."""
import argparse
import random
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from t01 import (
    ASSETS, CANDIDATES, MANIFEST, SCENES, VERSIONS,
    load_briefs, load_manifest, read_prompt, write_json,
)

SIZE = (1024, 1024)

# 렌더 지시가 없을 때 쓰는 값. 이 값이면 대비, 외곽선, 조명, 질감 효과가 더해지지 않는다.
NO_EFFECT = {"contrast": 1.0, "outline_px": 0, "light": "none", "grain": "dots"}

CENTER_SHAPES = ("circle", "square", "triangle", "diamond", "hexagon", "arch")
ICON_KINDS = ("square", "circle", "triangle")


def hex_to_rgb(code):
    """'#RRGGBB' 를 (R, G, B) 로 바꾼다."""
    code = code.lstrip("#")
    return tuple(int(code[i:i + 2], 16) for i in (0, 2, 4))


def _contrast_color(rgb):
    """배경 밝기에 따라 잘 보이는 아이콘 색(밝은 색 또는 어두운 색)을 고른다."""
    r, g, b = rgb
    return (24, 24, 24) if (0.299 * r + 0.587 * g + 0.114 * b) >= 128 else (240, 240, 240)


def draw_background(img, palette):
    """첫째 팔레트 색에서 둘째 팔레트 색으로 위에서 아래로 섞어 배경을 채운다."""
    top, bottom = palette[0], palette[1]
    w, h = img.size
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = 0.35 * y / max(h - 1, 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=color)


def draw_center_shape(draw, shape, color, center, radius):
    """중심 도형을 그린다. shape 는 CENTER_SHAPES 가운데 하나이다."""
    cx, cy = center
    r = radius
    if shape == "circle":
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    elif shape == "square":
        draw.rectangle([cx - r, cy - r, cx + r, cy + r], fill=color)
    elif shape == "triangle":
        draw.polygon([(cx, cy - r), (cx + r, cy + r), (cx - r, cy + r)], fill=color)
    elif shape == "diamond":
        draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=color)
    elif shape == "hexagon":
        k = r // 2
        draw.polygon([(cx - k, cy - r), (cx + k, cy - r), (cx + r, cy), (cx + k, cy + r), (cx - k, cy + r), (cx - r, cy)], fill=color)
    elif shape == "arch":
        draw.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=color)
        draw.rectangle([cx - r, cy, cx + r, cy + r], fill=color)
    else:
        raise ValueError("알 수 없는 중심 도형: %s (가능한 값: %s)" % (shape, ", ".join(CENTER_SHAPES)))


def draw_icon(draw, kind, box, color, outline_px=0, outline_color=None):
    """필수 요소 아이콘 하나를 box(x0, y0, x1, y1) 안에 그린다. kind 는 ICON_KINDS 가운데 하나이다."""
    x0, y0, x1, y1 = box
    width = int(outline_px)
    line = outline_color if (width > 0 and outline_color is not None) else None
    if kind == "square":
        draw.rectangle(box, fill=color, outline=line, width=width)
    elif kind == "circle":
        draw.ellipse(box, fill=color, outline=line, width=width)
    elif kind == "triangle":
        points = [((x0 + x1) // 2, y0), (x1, y1), (x0, y1)]
        draw.polygon(points, fill=color)
        if line is not None:
            draw.line(points + [points[0]], fill=line, width=width)
    else:
        raise ValueError("알 수 없는 아이콘 모양: %s (가능한 값: %s)" % (kind, ", ".join(ICON_KINDS)))


def _overlaps(a, b, gap):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def place_icons(rng, count, canvas, icon_size, avoid_box, gap=16):
    """아이콘 count 개의 자리를 중심 도형(avoid_box)과 서로 겹치지 않게 고른다."""
    w, h = canvas
    margin = 24
    boxes = []
    for _ in range(count):
        for _attempt in range(200):
            x = rng.randint(margin, w - margin - icon_size)
            y = rng.randint(margin, h - margin - icon_size)
            box = (x, y, x + icon_size, y + icon_size)
            if not _overlaps(box, avoid_box, gap) and all(not _overlaps(box, b, gap) for b in boxes):
                boxes.append(box)
                break
        else:
            raise RuntimeError("아이콘 자리를 찾지 못함. icon_size 를 줄이거나 중심 도형을 작게 한다")
    return boxes


def draw_noise(img, rng, grain, count, color):
    """노이즈 점을 그린다. grain 이 'dots' 이면 작은 점을, 'paper' 이면 무광 종이 같은 잔 얼룩을 흩뿌린다."""
    w, h = img.size
    draw = ImageDraw.Draw(img)
    if grain == "dots":
        for _ in range(count):
            x, y = rng.randrange(w), rng.randrange(h)
            r = rng.randint(1, 3)
            draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    elif grain == "paper":
        for _ in range(count * 4):
            x, y = rng.randrange(w), rng.randrange(h)
            base = img.getpixel((x, y))[:3]
            shift = rng.randint(-18, 18)
            draw.point((x, y), fill=tuple(max(0, min(255, c + shift)) for c in base))
    else:
        raise ValueError("알 수 없는 grain: %s (가능한 값: dots, paper)" % grain)


def apply_contrast(img, factor):
    """대비 계수를 적용한다. 1.0 이면 그대로이다."""
    return img if float(factor) == 1.0 else ImageEnhance.Contrast(img).enhance(float(factor))


def apply_light(img, light):
    """light 가 'top_left' 이면 왼쪽 위에 반투명 타원형 조명을 더한다. 'none' 이면 그대로이다."""
    if light == "none":
        return img
    if light != "top_left":
        raise ValueError("알 수 없는 light: %s (가능한 값: none, top_left)" % light)
    w, h = img.size
    mask = Image.new("L", img.size)
    ImageDraw.Draw(mask).ellipse([-w // 4, -h // 4, w // 2, h // 2], fill=70)
    glow = Image.new("RGBA", img.size, (255, 250, 230, 0))
    glow.putalpha(mask.filter(ImageFilter.GaussianBlur(min(w, h) / 14)))
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")


def _paste_scaled_text(img, text, height):
    """기본 비트맵 글꼴로 작게 쓴 글자를 height 높이 가까이 키워 흰 글자와 검은 테두리로 붙인다."""
    small = Image.new("L", (8 * len(text) + 8, 24), 0)
    ImageDraw.Draw(small).text((4, 4), text, fill=255, font=ImageFont.load_default())
    small = small.crop(small.getbbox())
    scale = max(1, height // small.size[1])
    nearest = getattr(Image, "Resampling", Image).NEAREST
    mask = small.resize((small.size[0] * scale, small.size[1] * scale), nearest)
    edge = mask.filter(ImageFilter.MaxFilter(5))
    x = (img.size[0] - mask.size[0]) // 2
    y = img.size[1] - mask.size[1] - img.size[1] // 12
    img.paste((0, 0, 0), (x, y), edge)
    img.paste((255, 255, 255), (x, y), mask)


def draw_watermark(img, text="SAMPLE"):
    """이미지 가운데 아래쪽에 워터마크 글자를 그린다."""
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=max(24, img.size[0] // 10))
    except TypeError:
        # Pillow 10.1 이전에는 기본 글꼴의 크기를 정할 수 없어, 작은 기본 글꼴로 쓴 글자를 키워 붙인다
        _paste_scaled_text(img, text, max(24, img.size[0] // 10))
        return
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    x = (img.size[0] - (right - left)) // 2
    y = img.size[1] - (bottom - top) - img.size[1] // 12
    draw.text((x, y), text, fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0))


def render_candidate(rng, palette, center_shape, icons, render=None, size=SIZE,
                     max_shift=40, center_radius=200, icon_size=120, noise_count=600):
    """후보 이미지 한 장을 그려 RGB 이미지로 돌려준다.

    rng          : seed 로 만든 난수 생성기(random.Random). 난수는 이 순서로만 쓴다.
                   1) 중심 도형 위치 이동 2) 아이콘 자리 3) 노이즈 점
    palette      : 장면 팔레트 2색. '#RRGGBB' 문자열 두 개
    center_shape : 중심 도형 이름 (CENTER_SHAPES 가운데 하나)
    icons        : 필수 요소 아이콘 모양 목록 (ICON_KINDS 에서 하나씩). 빼려는 아이콘은 넣지 않는다
    render       : 렌더 지시 dict. 키는 contrast, outline_px, light, grain 이고 값은 문자열이어도 된다.
                   빠진 키는 NO_EFFECT 의 값으로 그린다
    size         : (너비, 높이)
    나머지 인자(이동 폭, 도형 크기, 아이콘 크기, 노이즈 점 수)는 직접 정해 바꿀 수 있다.
    """
    settings = dict(NO_EFFECT)
    settings.update(render or {})
    pal = [hex_to_rgb(c) for c in palette]
    w, h = size
    img = Image.new("RGB", size)
    draw_background(img, pal)
    draw = ImageDraw.Draw(img)

    # 1) 중심 도형 위치 이동
    dx = rng.randint(-max_shift, max_shift)
    dy = rng.randint(-max_shift, max_shift)
    center = (w // 2 + dx, h // 2 + dy)
    radius = min(center_radius, min(w, h) // 4)
    draw_center_shape(draw, center_shape, pal[1], center, radius)
    avoid = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)

    # 2) 아이콘 자리
    icon_color = _contrast_color(pal[0])
    outline_color = _contrast_color(icon_color)
    for kind, box in zip(icons, place_icons(rng, len(icons), size, icon_size, avoid)):
        draw_icon(draw, kind, box, icon_color, int(settings["outline_px"]), outline_color)

    # 3) 노이즈 점
    draw_noise(img, rng, settings["grain"], noise_count, pal[1])

    img = apply_contrast(img, settings["contrast"])
    img = apply_light(img, settings["light"])
    return img.convert("RGB")


def parse_args():
    parser = argparse.ArgumentParser(description="공개 생성 규칙으로 후보 18개와 자산 매니페스트를 만든다")
    parser.add_argument("--seed-base", type=int, default=4100, help="seed 식의 4100 자리")
    parser.add_argument("--root", default=".", help="출력 폴더")
    parser.add_argument("--version", choices=VERSIONS, help="해당 버전의 장면 6개만 다시 생성한다")
    return parser.parse_args()


def generate_candidates(root, seed_base, version=None):
    briefs = load_briefs(Path.cwd())
    existing = load_manifest(root) if version else {}
    candidates = root / CANDIDATES
    candidates.mkdir(parents=True, exist_ok=True)
    staged_rows = {}

    with TemporaryDirectory(dir=candidates) as temporary:
        stage = Path(temporary)
        for asset, (scene, prompt_version) in ASSETS.items():
            if version and prompt_version != version:
                continue
            brief = briefs[scene]
            purpose = brief["purpose"]
            palette = purpose["palette"]
            if len(palette) != 2 or not all(re.fullmatch(r"#[0-9A-Fa-f]{6}", color) for color in palette):
                raise ValueError(f"{scene}: #RRGGBB 팔레트 두 색이 필요합니다.")
            template = Path("prompts") / f"{prompt_version}.txt"
            _, render = read_prompt(template)
            unknown = set(render) - set(NO_EFFECT) - {"noise_count"}
            if unknown:
                raise ValueError(f"{template}: 알 수 없는 렌더 지시 {sorted(unknown)}")
            noise_count = int(render.pop("noise_count", 600))
            if noise_count < 0 or noise_count > 100_000:
                raise ValueError(f"{template}: noise_count는 0~100000 사이여야 합니다.")
            seed = seed_base + (SCENES.index(scene) + 1) * 10 + VERSIONS.index(prompt_version) + 1
            required = brief["required_elements"]
            issue = None
            size = SIZE
            if asset == "scene_02__prompt_v1":
                size = (768, 1024)
                issue = "size_mismatch: 768×1024 PNG"
            if asset == "scene_05__prompt_v2":
                required = [item for item in required if item["name"] != "책장"]
                issue = "missing_required_element: 책장 아이콘 누락"
            with render_candidate(
                random.Random(seed), palette, purpose["center_shape"],
                [item["icon_kind"] for item in required], render, size, noise_count=noise_count,
            ) as image:
                if asset == "scene_04__prompt_v1":
                    draw_watermark(image)
                    issue = "forbidden_element: SAMPLE 워터마크"
                image.save(stage / f"{asset}.png", format="PNG")
            staged_rows[asset] = {
                "asset_id": asset, "scene_id": scene, "prompt_version": prompt_version,
                "filename": (CANDIDATES / f"{asset}.png").as_posix(),
                "model": "public-mock-v1", "seed_or_request_id": str(seed),
                "generated_at": "2026-12-08T00:00:00+09:00", "source": "public_procedural_rule",
                "license": "CC0-1.0", "expected_sample_issue": issue,
            }

        for asset in staged_rows:
            (stage / f"{asset}.png").replace(candidates / f"{asset}.png")
        existing.update(staged_rows)
        write_json(root / MANIFEST, [existing[asset] for asset in ASSETS])

    print(f"이번에 생성 {len(staged_rows)} / 전체 후보 {len(existing)} / 매니페스트 {MANIFEST}")


def main():
    args = parse_args()
    try:
        generate_candidates(Path(args.root), args.seed_base, args.version)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        raise SystemExit(f"[Fail] {error}") from None


if __name__ == "__main__":
    main()
