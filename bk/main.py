

import json
import subprocess
import sys
from pathlib import Path

# 基準ディレクトリ
BASE_DIR = Path(__file__).resolve().parent

# プロジェクト内のパス
TEMP_DIR = BASE_DIR / "temp"
OUTPUT_DIR = BASE_DIR / "output"
SCRIPTS_DIR = BASE_DIR / "scripts"
SCRIPT_FILE = BASE_DIR / "script.json"

# 外部実行環境
KOKORO_PYTHON = Path(
    r"C:\kokoro\.venv\Scripts\python.exe"
)



def generate_video(image, audio, output):

    if not image.is_file():
        raise FileNotFoundError(image)

    if not audio.is_file():
        raise FileNotFoundError(audio)

    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-i", str(image),
        "-i", str(audio),
        "-vf",
        "scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,"
        "setsar=1",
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

    subprocess.run(command, check=True)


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

    subprocess.run(command, check=True)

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

    subprocess.run(command, check=True)

    if not output.is_file():
        raise FileNotFoundError(output)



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

    print(f"Title: {script['title']}")
    print(f"Total scenes: {len(scenes)}")

    for index, scene in enumerate(scenes, start=1):

        print(f"Generating scene {index}/{len(scenes)}")

        image = BASE_DIR / scene["image"]

        if not image.is_file():
            raise FileNotFoundError(image)

        audio = TEMP_DIR / f"scene_{index:03d}.wav"

        generate_audio(
            scene,
            audio,
            script.get("language", "ja")
        )

        scene_output = TEMP_DIR / f"scene_{index:03d}.mp4"

        generate_video(image, audio, scene_output)

        videos.append(scene_output)

    print("Concatenating videos...")

    concatenate_videos(videos, output)

    print(f"Completed: {output}")


if __name__ == "__main__":
    main()
