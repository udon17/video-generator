"""Silent vertical short. Edit SHOTS in display order to reuse."""
import sys
from pathlib import Path
import subprocess
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent.parent / "shared"))
from episode_assets import resolve_asset

# The supplied filenames run in reverse order relative to the artwork.
SHOTS = [
    "04_festival.png",   # station
    "03_vending.png",    # classroom
    "02_classroom.png",  # vending machine
    "01_station.png",    # festival
]
W, H = 1080, 1920
FPS = 30
HOLD = FPS * 5
FADE = 15
MAX_ZOOM = 1.045
OUTPUT = ROOT / "summer_001.mp4"


def frame(image, progress):
    # Floating-point crop edges keep the push-in smooth at subpixel speeds.
    scale = max(W / image.width, H / image.height) * (1 + (MAX_ZOOM - 1) * progress)
    x = max(0, (image.width - W / scale) / 2)
    y = max(0, (image.height - H / scale) / 2)
    return image.resize((W, H), Image.Resampling.BICUBIC,
                        box=(x, y, image.width - x, image.height - y))


def render(images):
    half = FADE // 2

    def shot(index, t):
        start = index * HOLD - (half if index else 0)
        end = (index + 1) * HOLD - 1 + (half if index < len(images) - 1 else 0)
        return frame(images[index], (t - start) / (end - start))

    for t in range(len(images) * HOLD):
        # Center each dissolve on its five-second boundary without shortening the film.
        boundary = (t + half) // HOLD
        offset = t - boundary * HOLD
        if 0 < boundary < len(images) and -half <= offset <= half:
            weight = (offset + half + 0.5) / FADE
            yield Image.blend(shot(boundary - 1, t), shot(boundary, t), weight)
        else:
            yield shot(t // HOLD, t)


def main():
    images = []
    for name in SHOTS:
        with Image.open(resolve_asset(ROOT, Path("assets") / name, "background")) as src:
            images.append(src.convert("RGB"))

    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-framerate", str(FPS), "-i", "pipe:0", "-an",
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:v", "libx264", "-preset", "fast", "-crf", "16",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUTPUT)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as stream:
            for i, image in enumerate(render(images), 1):
                stream.write(image.tobytes())
                if i % HOLD == 0:
                    print(i, "frames", flush=True)
        if encoder.wait():
            raise subprocess.CalledProcessError(encoder.returncode, cmd)
    print(OUTPUT)


if __name__ == "__main__":
    main()
