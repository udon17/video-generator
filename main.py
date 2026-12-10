
import json
import subprocess
import sys
from pathlib import Path

from scripts.renderer import generate_video as render_scene

# ==========================================
# 設定
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

TEMP_DIR = BASE_DIR / "temp"
OUTPUT_DIR = BASE_DIR / "output"
SCRIPTS_DIR = BASE_DIR / "scripts"
SCRIPT_FILE = BASE_DIR / "script.json"

KOKORO_PYTHON = Path(
    r"C:\kokoro\.venv\Scripts\python.exe"
)


# ==========================================
# 共通処理
# ==========================================

def run(command, cwd=None):

    subprocess.run(
        command,
        check=True,
        cwd=cwd
    )


def require_file(path):

    if not path.is_file():
        raise FileNotFoundError(path)

    return path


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
# 音声合成
# ==========================================

def generate_audio(scene, output, default_language):

    language = scene.get("language", default_language)
    text = scene["text"]
    speed = scene.get("speed", 1.0)

    if not text.strip():
        raise ValueError("Text is empty.")

    if language == "en":

        command = [
            str(KOKORO_PYTHON),
            str(SCRIPTS_DIR / "tts_en.py"),
            "--text", text,
            "--voice", str(scene.get("voice", "af_heart")),
            "--output", str(output),
            "--speed", str(speed)
        ]

    elif language == "ja":

        command = [
            sys.executable,
            str(SCRIPTS_DIR / "tts_ja.py"),
            "--text", text,
            "--speaker", str(scene.get("voice", 3)),
            "--output", str(output),
            "--speed", str(speed)
        ]

    else:

        raise ValueError(
            f"Unsupported language: {language}"
        )

    output.unlink(missing_ok=True)

    run(command)

    require_file(output)


# ==========================================
# 効果音の合成
# ==========================================

def mix_sound_effect(audio, se, output):

    se_file = require_file(
        BASE_DIR / se["file"]
    )

    volume = float(se.get("volume", 0.25))

    command = [
        "ffmpeg",
        "-y",
        "-i", str(audio),
        "-i", str(se_file),
        "-filter_complex",
        (
            f"[1:a]volume={volume}[effect];"
            "[0:a][effect]amix="
            "inputs=2:duration=first:normalize=0[a]"
        ),
        "-map", "[a]",
        "-ar", "48000",
        "-ac", "2",
        "-c:a", "pcm_s16le",
        str(output)
    ]

    run(command)

    return output


# ==========================================
# シーン動画の生成
# ==========================================

def generate_video(image, audio, output):

    require_file(image)
    require_file(audio)

    command = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-framerate", "30",
        "-i", str(image),
        "-i", str(audio),
        "-vf",
        (
            "scale=1920:1080:"
            "force_original_aspect_ratio=decrease,"
            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,"
            "setsar=1"
        ),
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-c:a", "aac",
        "-ar", "48000",
        "-ac", "2",
        "-b:a", "192k",
        "-r", "30",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-movflags", "+faststart",
        str(output)
    ]

    run(command)


# ==========================================
# 動画連結
# ==========================================

def concatenate_videos(videos, output):

    concat_file = TEMP_DIR / "concat.txt"

    with concat_file.open("w", encoding="utf-8") as f:

        for video in videos:
            f.write(f"file '{video.name}'\n")

    command = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        "-movflags", "+faststart",
        str(output)
    ]

    run(command)


# ==========================================
# 字幕生成
# ==========================================

def srt_timestamp(seconds):

    milliseconds = max(0, round(seconds * 1000))

    hours, remainder = divmod(milliseconds, 3600000)
    minutes, remainder = divmod(remainder, 60000)
    secs, millis = divmod(remainder, 1000)

    return (
        f"{hours:02d}:{minutes:02d}:"
        f"{secs:02d},{millis:03d}"
    )


def generate_subtitles(entries, output):

    with output.open("w", encoding="utf-8") as f:

        for index, entry in enumerate(entries, start=1):

            start = srt_timestamp(entry["start"])
            end = srt_timestamp(entry["end"])

            f.write(
                f"{index}\n"
                f"{start} --> {end}\n"
                f"{entry['text']}\n\n"
            )

    print(f"Subtitles generated: {output}")


# ==========================================
# BGM・字幕の最終合成
# ==========================================

def render_final(video, script, output):

    subtitles = script.get("subtitles", {})
    bgm = script.get("bgm", {})

    subtitle_enabled = subtitles.get("enabled", False)
    bgm_enabled = bgm.get("enabled", False)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video)
    ]

    # BGM入力
    if bgm_enabled:

        bgm_file = require_file(
            BASE_DIR / bgm["file"]
        )

        command.extend([
            "-stream_loop", "-1",
            "-i", str(bgm_file)
        ])

    # 字幕の焼き込み
    if subtitle_enabled:

        font = subtitles.get("font", "Meiryo")
        font_size = int(subtitles.get("font_size", 24))

        subtitle_filter = (
            "subtitles=subtitle.srt:"
            "charenc=UTF-8:"
            "force_style='"
            f"FontName={font},"
            f"FontSize={font_size},"
            "PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,"
            "BorderStyle=1,"
            "Outline=2,"
            "Shadow=0,"
            "Alignment=2,"
            "MarginV=15'"
        )

        command.extend([
            "-vf", subtitle_filter,
            "-c:v", "libx264",
            "-crf", "20",
            "-pix_fmt", "yuv420p"
        ])

    else:

        command.extend([
            "-c:v", "copy"
        ])

    # BGM音声合成
    if bgm_enabled:

        volume = float(bgm.get("volume", 0.12))

        command.extend([
            "-filter_complex",
            (
                f"[1:a]volume={volume}[music];"
                "[0:a][music]amix="
                "inputs=2:duration=first:"
                "normalize=0[a]"
            ),
            "-map", "0:v:0",
            "-map", "[a]",
            "-c:a", "aac",
            "-b:a", "192k"
        ])

    else:

        command.extend([
            "-map", "0:v:0",
            "-map", "0:a:0",
            "-c:a", "copy"
        ])

    command.extend([
        "-movflags", "+faststart",
        str(output)
    ])

    # Windowsの字幕パスのエスケープ問題を回避
    run(command, cwd=TEMP_DIR)


# ==========================================
# メイン処理
# ==========================================

def main():

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with SCRIPT_FILE.open(encoding="utf-8-sig") as f:
        script = json.load(f)

    scenes = script["scenes"]

    if not scenes:
        raise ValueError("No scenes found.")

    output = OUTPUT_DIR / script["output"]

    videos = []
    subtitle_entries = []

    current_time = 0.0

    print(f"Title: {script['title']}")
    print(f"Total scenes: {len(scenes)}")

    for index, scene in enumerate(scenes, start=1):

        print(f"Generating scene {index}/{len(scenes)}")

        image = require_file(
            BASE_DIR / scene["image"]
        )

        # ナレーション生成
        audio = TEMP_DIR / f"scene_{index:03d}.wav"

        generate_audio(
            scene,
            audio,
            script.get("language", "ja")
        )

        # 効果音合成
        if scene.get("se"):

            mixed_audio = (
                TEMP_DIR / f"mixed_{index:03d}.wav"
            )

            audio = mix_sound_effect(
                audio,
                scene["se"],
                mixed_audio
            )

        # シーン動画生成
        scene_output = (
            TEMP_DIR / f"scene_{index:03d}.mp4"
        )

        # generate_video(
        #     image,
        #     audio,
        #     scene_output
        # )

        render_scene(
            image,
            audio,
            scene_output,
            scene
        )


        videos.append(scene_output)

        # 字幕表示時間の算出
        duration = get_duration(scene_output)

        subtitle_entries.append({
            "start": current_time,
            "end": current_time + duration,
            "text": scene.get("subtitle", scene["text"])
        })

        current_time += duration

    # 動画連結
    print("Concatenating videos...")

    merged_video = TEMP_DIR / "merged.mp4"

    concatenate_videos(
        videos,
        merged_video
    )

    # 字幕ファイル生成
    subtitle_file = TEMP_DIR / "subtitle.srt"

    generate_subtitles(
        subtitle_entries,
        subtitle_file
    )

    # YouTube投稿用SRTファイル
    output_srt = output.with_suffix(".srt")

    output_srt.write_bytes(
        subtitle_file.read_bytes()
    )

    # 最終合成
    print("Rendering final video...")

    render_final(
        merged_video,
        script,
        output
    )

    print(f"Completed: {output}")
    print(f"Subtitles: {output_srt}")


if __name__ == "__main__":
    main()
