# video-generator の共通素材

各話のスクリプトは `shared/episode_assets.py` を使い、スクリプトの位置を基準に素材を検索します。各話の同じ相対パスにファイルがあればそちらを優先します。見つからなければ共通版を探し、両方にない場合は検索先を表示します。完成フレームは各話専用です。

| 指定 | 各話での優先先 | 共通の検索先 |
| --- | --- | --- |
| character に assets/researcher.png | assets/researcher.png | shared/characters/researcher/researcher.png |
| character に assets/professor.png | assets/professor.png | shared/characters/professor/professor.png |
| character に assets/researcher/smile.png | assets/researcher/smile.png | shared/characters/researcher/smile.png |
| background に assets/classroom.png | assets/classroom.png | shared/backgrounds/classroom.png |
| background に assets/antarctic.png | assets/antarctic.png | shared/backgrounds/antarctic.png |
| se に pop または sparkle | sounds/名前.wav | shared/sounds/名前.wav |
| BGM は自動指定 | sounds/bgm.wav | shared/sounds/bgm.wav |

## 素材を追加する

- 共通背景は shared/backgrounds に置き、台本で `"background": "assets/新しい背景.png"` と指定します。各話だけで使う画像はその話の assets に置きます。
- 表情差分は透過 PNG を shared/characters/役名/ に入れます。例えば研究員の笑顔なら上表の smile.png の指定を使います。博士なら researcher を professor に置き換えます。smile.png は説明用の例です。既存の基本画像に限り、従来の短い指定を使えます。
- 共通効果音は shared/sounds に WAV で追加し、se に拡張子を除いた名前を指定します。空文字で効果音なしになります。各話専用の音源はその話の sounds に置きます。
- 同名でも内容が異なる場合は、各話のローカル版を残すか別名で登録してください。共通素材を移行するときは Get-FileHash で内容を照合し、参照と生成を検証してから一致する複製だけを整理します。

## 新しい話を追加する

1. プロジェクト直下に新しいフォルダを作り、antarctica_kettle の generate_frames.py、render_pilot.py、style.json、scenes.json をコピーします。assets と sounds は専用素材がある場合に作成します。
2. render_pilot.py の出力 MP4 名を変更し、scenes.json に台本と素材を指定します。共通素材のコピーは不要です。
3. 各話のフォルダで `python generate_frames.py` を実行し、frames 内の画像を確認します。VOICEVOX を起動し、FFmpeg を使える環境で `python render_pilot.py` を実行します。

bubble_episode は生成済みの frames を直接使用します。dreamcore/summer_001 は SHOTS の画像名を各話の assets、次に shared/backgrounds から検索します。ルートの旧 main.py と assets は別系統です。
