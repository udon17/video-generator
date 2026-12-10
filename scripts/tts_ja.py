
import json
import argparse
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:50021"


def generate_audio(text, speaker, output, speed=1.0):

    # 音声合成用のクエリを生成
    params = urlencode({
        "text": text,
        "speaker": speaker
    })

    request = Request(
        f"{BASE_URL}/audio_query?{params}",
        method="POST"
    )

    with urlopen(request, timeout=120) as response:
        query = json.loads(response.read())

    query["speedScale"] = speed

    # WAVデータを生成
    params = urlencode({
        "speaker": speaker
    })

    request = Request(
        f"{BASE_URL}/synthesis?{params}",
        data=json.dumps(query).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urlopen(request, timeout=120) as response:
        audio = response.read()

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(audio)

    print(f"Audio generated: {output}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--text", required=True)
    parser.add_argument("--speaker", type=int, default=3)
    parser.add_argument("--output", required=True)
    parser.add_argument("--speed", type=float, default=1.0)

    args = parser.parse_args()

    generate_audio(
        args.text,
        args.speaker,
        args.output,
        args.speed
    )
