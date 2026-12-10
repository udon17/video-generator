
import math
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

WIDTH = 1920
HEIGHT = 1080
FPS = 30


def get_duration(path):

    result = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path)
        ],
        text=True
    )

    return float(result.strip())


# ==========================================
# アニメーション
# ==========================================

def create_motion_filter(effect, frames):

    progress = f"on/{max(frames - 1, 1)}"

    center_x = "(iw-iw/zoom)/2"
    center_y = "(ih-ih/zoom)/2"

    effects = {
        "none": (
            "1",
            center_x,
            center_y
        ),
        "zoom_in": (
            f"1+0.12*{progress}",
            center_x,
            center_y
        ),
        "zoom_out": (
            f"1.12-0.12*{progress}",
            center_x,
            center_y
        ),
        "pan_left": (
            "1.2",
            f"(iw-iw/zoom)*{progress}",
            center_y
        ),
        "pan_right": (
            "1.2",
            f"(iw-iw/zoom)*(1-{progress})",
            center_y
        )
    }

    if effect not in effects:
        raise ValueError(f"Unknown effect: {effect}")

    zoom, x, y = effects[effect]

    return (
        "scale=3840:2160:"
        "force_original_aspect_ratio=decrease:"
        "force_divisible_by=2,"
        "pad=3840:2160:(ow-iw)/2:(oh-ih)/2,"
        "setsar=1,"
        f"zoompan=z='{zoom}':"
        f"x='{x}':"
        f"y='{y}':"
        f"d={frames}:"
        f"s={WIDTH}x{HEIGHT}:"
        f"fps={FPS},"
        "setsar=1"
    )


# ==========================================
# タイトル生成
# ==========================================

def create_title_file(title, output):

    title = str(title)

    title = (
        title.replace("\\", "＼")
        .replace("{", "｛")
        .replace("}", "｝")
        .replace("\r", "")
        .replace("\n", r"\N")
    )

    path = output.parent / (
        output.stem + "_title.ass"
    )

    content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Meiryo,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3,0,8,50,50,45,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,9:59:59.00,Title,,0,0,0,,{title}
"""

    path.write_text(content, encoding="utf-8")

    return path


# ==========================================
# 動画生成
# ==========================================

def generate_video(image, audio, output, scene):

    image = Path(image).resolve()
    audio = Path(audio).resolve()
    output = Path(output).resolve()

    for path in (image, audio):

        if not path.is_file():
            raise FileNotFoundError(path)

    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    duration = get_duration(audio)

    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid audio duration.")

    frames = math.ceil(duration * FPS)

    effect = scene.get("effect", "none")
    character = scene.get("character")
    title = scene.get("title")

    fade_in = float(scene.get("fade_in", 0))
    fade_out = float(scene.get("fade_out", 0))

    if fade_in < 0 or fade_out < 0:
        raise ValueError("Invalid fade duration.")

    fade_in = min(fade_in, duration / 2)
    fade_out = min(fade_out, duration / 2)

    command = [
        "ffmpeg",
        "-y",
        "-filter_complex_threads", "1",
        "-i", str(image),
        "-i", str(audio)
    ]

    filters = [
        "[0:v]"
        + create_motion_filter(effect, frames)
        + "[bg]"
    ]

    current = "bg"

    # キャラクター合成
    if character:

        character_file = (
            BASE_DIR / character["file"]
        )

        if not character_file.is_file():
            raise FileNotFoundError(character_file)

        command.extend([
            "-i", str(character_file)
        ])

        scale = float(
            character.get("scale", 0.5)
        )

        if not 0 < scale <= 1:
            raise ValueError("Invalid character scale.")

        character_height = max(
            2, round(HEIGHT * scale / 2) * 2
        )

        position = character.get(
            "position", "right"
        )

        positions = {
            "left": "40",
            "center": "(W-w)/2",
            "right": "W-w-40"
        }

        if position not in positions:
            raise ValueError(
                f"Unknown position: {position}"
            )

        x = positions[position]
        y = "H-h-80"

        filters.append(
            "[2:v]format=rgba,"
            f"scale=-2:{character_height}"
            "[char]"
        )

        filters.append(
            f"[{current}][char]"
            f"overlay=x={x}:y={y}:"
            "repeatlast=1[composite]"
        )

        current = "composite"

    # タイトル合成
    if title:

        title_file = create_title_file(
            title, output
        )

        filters.append(
            f"[{current}]"
            f"ass={title_file.name}[titled]"
        )

        current = "titled"

    # フェードイン
    if fade_in > 0:

        filters.append(
            f"[{current}]"
            f"fade=t=in:st=0:d={fade_in}"
            "[fadein]"
        )

        current = "fadein"

    # フェードアウト
    if fade_out > 0:

        start = duration - fade_out

        filters.append(
            f"[{current}]"
            f"fade=t=out:st={start}:d={fade_out}"
            "[fadeout]"
        )

        current = "fadeout"

    filters.append(
        f"[{current}]null[v]"
    )

    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[v]",
        "-map", "1:a:0",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-ar", "48000",
        "-ac", "2",
        "-b:a", "192k",
        "-t", str(duration),
        "-movflags", "+faststart",
        str(output)
    ])

    subprocess.run(
        command,
        check=True,
        cwd=output.parent
    )

    print(f"Rendered: {output}")
