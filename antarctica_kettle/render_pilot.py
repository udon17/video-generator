import json, subprocess, urllib.request, urllib.parse
import sys
import numpy as np
from pathlib import Path
from scene_lines import shots
ROOT=Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "shared"))
from episode_assets import frame_path, resolve_asset

VOICEVOX='http://127.0.0.1:50021'
VOICES={'narrator':2,'researcher':43,'professor':42}
SPEED={'narrator':1.08,'researcher':1.15,'professor':0.98}
def ff(*args):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True,cwd=ROOT)
def post(endpoint,params,body=None):
    url=VOICEVOX+'/'+endpoint+'?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,data=body if body is not None else b'',headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=120) as res: return res.read()

RATE = 44100
FPS = 30
STEP = RATE // FPS
EFFECTS = {"01": "pop", "03": "sparkle"}


def pcm(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                   "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    return np.frombuffer(raw, dtype="<f4")


def main(reuse_audio=False):
    output = ROOT / "antarctica_kettle.mp4"
    if output.exists():
        raise FileExistsError(output)
    temp = ROOT / "temp"
    temp.mkdir(exist_ok=True)
    lines = list(shots(json.loads((ROOT / "scenes.json").read_text(encoding="utf8"))))
    end = lines.pop()
    assert end["layout"] == "end"
    bgm = pcm(resolve_asset(ROOT, "sounds/bgm.wav", "sound"))
    timeline, audio = [], []
    for scene in lines:
        frame = frame_path(ROOT, scene["frame"])
        role = scene["role"]
        speaker = VOICES[role]
        text = scene.get("reading", scene["text"])
        wav = temp / (frame.stem + ".wav")
        if not reuse_audio:
            query = json.loads(post("audio_query", {"text": text, "speaker": speaker}))
            query["speedScale"] = SPEED[role]
            query["postPhonemeLength"] = .12 if scene.get("pause") else .35
            wav.write_bytes(post("synthesis", {"speaker": speaker}, json.dumps(query).encode()))
        voice = pcm(wav)
        if scene.get("pause"):
            # Remove only the extra synthesis tail, keeping the final syllable.
            voice = voice[:-round(.08 * RATE)]
        effect = EFFECTS.get(frame.stem, scene["se"])
        if effect:
            se = pcm(resolve_asset(ROOT, f"sounds/{effect}.wav", "sound"))
            voice = voice.copy()
            voice[:len(se)] += .32 * se
        # AAC overlap must finish before the 45 silent frames begin.
        guard = 1920 if scene.get("pause") else 0
        frames = (len(voice) + guard + STEP - 1) // STEP
        pad = frames * STEP - len(voice)
        audio.append(np.pad(voice, (pad - guard, guard) if guard else (0, pad)))
        timeline.append([frame.name, frames])
        print(frame.name, speaker, frames, flush=True)

    spoken = np.concatenate(audio)
    mix = spoken + .25 * np.resize(bgm, len(spoken))
    hold = round(lines[-1]["pause"] * FPS)
    timeline[-1][1] += hold
    card = frame_path(ROOT, end["frame"])
    timeline.append([card.name, round(end["duration"] * FPS)])
    total = sum(count for _, count in timeline)
    (temp / "timeline.json").write_text(json.dumps(timeline))
    # Encode audio once. Keep AAC transform overlap outside the silent hold.
    track = temp / "track.f32"
    if guard:
        mix[-guard:] = 0
    np.pad(mix, (0, total * STEP - len(mix))).astype("<f4").tofile(track)
    manifest = temp / "images.txt"
    entries = []
    for name, count in timeline:
        entries.extend([f"file '../frames/{name}'", "option framerate 30", f"duration {count/FPS:.9f}"])
    entries.extend([f"file '../frames/{card.name}'", "option framerate 30"])
    manifest.write_text("\n".join(entries)+"\n", encoding="utf8")
    movie = temp / "render.mp4"
    ff("-filter_threads",1,"-threads",1,"-f","concat","-safe","0","-i",manifest,"-f","f32le","-ar",RATE,"-ac","1","-i",track,
       "-vf","fps=30,format=yuv420p","-t",f"{total/FPS:.9f}",
       "-c:v","libx264","-threads",3,"-preset","veryfast","-crf","20",
       "-af","alimiter=limit=0.95:latency=1","-c:a","aac","-b:a","128k",
       "-movflags","+faststart",movie)
    decoded = pcm(movie)
    if np.any(decoded[len(mix):]):
        raise ValueError("Audio detected in silent hold")
    movie.rename(output)
    print(output)


if __name__ == "__main__":
    main()
