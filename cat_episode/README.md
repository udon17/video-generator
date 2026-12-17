# エピソード用の画像合成

このフォルダで `python generate_frames.py` を実行します。Pillow 10.2.0 で検証済みです。scenes.json に指定した frames 内の PNG を上書きします。

## 台本

配列順が再生順です。各シーンに role（narrator / researcher / professor）、text（字幕兼読み上げ）、frame（例 `frames/00.png`）、se（空文字 / pop / sparkle）、layout を指定してください。reading は音声だけを変更する任意項目です。パスはこのフォルダからの相対指定です。

| layout | 追加する項目 | 表示 |
| --- | --- | --- |
| title | background | 字幕なしの全面画像 |
| dialogue | background, character | 帯状の背景、透過PNG、字幕 |
| photo | background | 全面画像、字幕 |
| black | character | 黒地、透過PNG、字幕 |

全面画像は1080×1920ならそのまま表示します。縦横比が違う場合、title は余白を付け、photo は中央を切り抜きます。キャラクターは透明余白を除いて配置します。role に応じた位置を変える場合はシーンに `"position": {"width": 690, "y": 802}` を追加します。width の代わりに height も使用できます。x を省略すると中央揃えです。

style.json でフォント、ウェイト、サイズ、話者名、既定位置を変更できます。font にはフォントファイルのパスまたはインストール済みのファイル名を指定します。固定ウェイトの書体では weight を無視します。シーンの label で話者名を上書きできます。本文の手動改行は JSON の `\n` で指定します。自動縮小しても3行に収まらない場合はセリフを分割してください。

動画化は別工程です。VOICEVOX と FFmpeg を準備して `python render_pilot.py` を実行すると episode_002.mp4 を出力します。別の話数では出力ファイル名を変更してください。
