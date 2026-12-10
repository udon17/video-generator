
import sys
import argparse
from pathlib import Path

import soundfile as sf
from kokoro_onnx import Kokoro

KOKORO_DIR = Path(r"C:\kokoro")


def generate_audio(text, voice, output, speed=1.0):

    kokoro = Kokoro(
        str(KOKORO_DIR / "kokoro-v1.0.onnx"),
        str(KOKORO_DIR / "voices-v1.0.bin")
    )

    samples, sample_rate = kokoro.create(
        text,
        voice=voice,
        speed=speed,
        lang="en-us"
    )

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    sf.write(str(output), samples, sample_rate)

    print(f"Audio generated: {output}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--text", required=True)
    parser.add_argument("--voice", default="af_heart")
    parser.add_argument("--output", required=True)
    parser.add_argument("--speed", type=float, default=1.0)

    args = parser.parse_args()

    generate_audio(
        args.text,
        args.voice,
        args.output,
        args.speed
    )
