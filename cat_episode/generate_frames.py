"""Render the episode's scene list using local images and Pillow."""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "shared"))
from episode_assets import resolve_asset

SIZE = (1080, 1920)
BICUBIC = Image.Resampling.BICUBIC


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def load_font(style, size):
    path = ROOT / style["font"]
    font = ImageFont.truetype(str(path) if path.is_file() else style["font"], size)
    try:
        axes = font.get_variation_axes()
    except OSError:  # Static fonts such as Meiryo Bold
        return font
    font.set_variation_by_axes([
        style["weight"] if axis["name"] == b"Weight" else axis["default"]
        for axis in axes
    ])
    return font


def load_image(name, kind="background"):
    with Image.open(resolve_asset(ROOT, name, kind)) as source:
        return ImageOps.exif_transpose(source).convert("RGBA")


def cover(image, size):
    scale = max(size[0] / image.width, size[1] / image.height)
    w = max(size[0], int(image.width * scale))
    h = max(size[1], int(image.height * scale))
    x, y = (w - size[0]) // 2, (h - size[1]) // 2
    return image.resize((w, h), BICUBIC).crop((x, y, x + size[0], y + size[1]))


def add_character(canvas, scene, style):
    actor = load_image(scene["character"], "character")
    bounds = actor.getbbox()
    if not bounds:
        raise ValueError("キャラクターが全透明です")
    actor = actor.crop(bounds)
    pos = scene.get("position") or style["positions"][scene["role"]]
    if "width" in pos:
        w = pos["width"]
        h = int(actor.height * w / actor.width)
    else:
        h = pos["height"]
        w = round(actor.width * h / actor.height)
    actor = actor.resize((w, h), BICUBIC)
    canvas.paste(actor, (pos.get("x", (1080 - w) // 2), pos["y"]), actor)


def wrap(text, font, width=910):
    for paragraph in text.split("\n"):
        line = ""
        for char in paragraph:
            limit = width + 26 if char in "、。！？）」』】" else width
            if font.getlength(line + char) > limit:
                split = len(line)
                if char in "、。！？）」』】" or line.endswith(("「", "（", "『", "【")):
                    split -= 1
                yield line[:split].rstrip()
                line = line[split:]
            line += char
        yield line.rstrip()


def captions(canvas, scene, style):
    draw = ImageDraw.Draw(canvas)
    top = scene.get("caption_y", 1450)
    draw.rounded_rectangle((50, top, 1030, top + 335), radius=35, fill="#153A56")
    label = scene.get("label", style["labels"].get(scene["role"], scene["role"]))
    font = load_font(style, style["label_size"])
    draw.text((540, top + 25), label, font=font, fill="#A9E8FF", anchor="mt")
    for size in range(style["body_size"], 31, -1):
        font = load_font(style, size)
        lines = list(wrap(scene["text"], font))
        if len(lines) <= 3:
            break
    else:
        raise ValueError("字幕が3行に収まりません。シーンを分割してください")
    for i, line in enumerate(lines):
        draw.text((540, top + 91 + 75 * i), line, font=font, fill="white", anchor="mt")


def render(scene, style):
    layout = scene["layout"]
    canvas = Image.new("RGB", SIZE, "black" if layout == "black" else "#E8F6FF")
    if layout == "title":
        # Keep the entire approved artwork visible, including the title text.
        artwork = ImageOps.contain(load_image(scene["background"]), SIZE, BICUBIC)
        canvas = Image.new("RGB", SIZE, "white")
        canvas.paste(artwork, ((1080 - artwork.width) // 2, (1920 - artwork.height) // 2), artwork)
        return canvas
    if layout in ("photo", "dialogue"):
        dialogue = layout == "dialogue"
        bg = cover(load_image(scene["background"]), (1080, 860) if dialogue else SIZE)
        canvas.paste(bg, (0, 270 if dialogue else 0), bg)
    elif layout != "black":
        raise ValueError(f"不明なレイアウト {layout}")
    if layout in ("dialogue", "black"):
        add_character(canvas, scene, style)
    if scene.get("note"):
        draw = ImageDraw.Draw(canvas)
        font = load_font(style, 34)
        right = 72 + round(font.getlength(scene["note"]))
        draw.rounded_rectangle((32, 230, right, 306), radius=18, fill="#153A56")
        draw.text((52, 250), scene["note"], font=font, fill="white", anchor="lt")
    captions(canvas, scene, style)
    return canvas


def main():
    style = read_json("style.json")
    frames = (ROOT / "frames").resolve()
    seen = set()
    for scene in read_json("scenes.json"):
        path = (ROOT / scene["frame"]).resolve()
        if frames not in path.parents or path.suffix.lower() != ".png" or path in seen:
            raise ValueError(f"frames内の重複しないPNGを指定してください {path}")
        seen.add(path)
        canvas = render(scene, style)
        path.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(path)
        print(scene["frame"])


if __name__ == "__main__":
    main()

