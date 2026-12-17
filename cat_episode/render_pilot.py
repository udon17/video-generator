import json, subprocess, urllib.request, urllib.parse, wave
import sys
from pathlib import Path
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
def main():
    scenes=json.loads((ROOT/'scenes.json').read_text(encoding='utf-8')); temp=ROOT/'temp'; temp.mkdir(exist_ok=True)
    bgm = resolve_asset(ROOT, "sounds/bgm.wav", "sound")
    for i,s in enumerate(scenes):
        frame = frame_path(ROOT, s["frame"])
        if s["se"]:
            effect = resolve_asset(ROOT, f"sounds/{s['se']}.wav", "sound")
        role=s['role']; audio=temp/f'{i:02}.wav'; video=temp/f'{i:02}.mp4'
        q=json.loads(post('audio_query',{'text':s.get('reading',s['text']),'speaker':VOICES[role]}));q['speedScale']=SPEED[role];q['postPhonemeLength']=.35
        audio.write_bytes(post('synthesis',{'speaker':VOICES[role]},json.dumps(q).encode('utf-8')))
        with wave.open(str(audio),'rb') as f: duration=f.getnframes()/f.getframerate()
        args=['-loop','1','-framerate','30','-i',frame,'-i',audio]
        if s['se']:
            args+=['-i',effect,'-filter_complex','[1:a]aresample=44100[v];[2:a]volume=0.32,aresample=44100[e];[v][e]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]','-map','0:v','-map','[a]']
        else: args+=['-map','0:v','-map','1:a']
        ff(*args,'-t',f'{duration:.4f}','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-ar','44100','-ac','1',video)
        print(f'{i+1}/{len(scenes)} OK',flush=True)
    concat=temp/'concat.txt';concat.write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(len(scenes))),encoding='utf-8'); joined=temp/'joined.mp4';ff('-f','concat','-safe','0','-i',concat,'-c','copy',joined)
    output = ROOT / 'episode_002.mp4'
    ff('-i',joined,'-stream_loop','-1','-i',bgm,'-filter_complex','[1:a]volume=0.25[b];[0:a][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',output)
    print('Created:',output)
if __name__=='__main__': main()
