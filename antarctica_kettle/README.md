# antarctica_kettle

## TODO

- [ ] scenes.json の 00〜09 に話者、台本、レイアウト、素材を指定する。各 _todo は編集メモで、入力後に削除できる。
- [ ] 必要な専用画像を assets に追加する。共通素材は antarctic.png、classroom.png、researcher.png、professor.png。
- [ ] 台本と素材が確定したら、このフォルダで `python generate_frames.py` を実行し、frames/00.png〜09.png を確認する。
- [ ] 動画化するときは VOICEVOX を起動し、FFmpeg が使える環境で `python render_pilot.py` を実行する。出力は antarctica_kettle.mp4。

## シーンの入力方法

配列順が再生順。未入力のままでは生成できない。

- role は narrator（ナレーター）、researcher（お豆腐研究員）、professor（博士）から選択。
- text は字幕兼セリフ。表示と読み上げを分けるときだけ、同じシーンに `"reading": "読み上げ用のセリフ"` を追加する。空文字を指定すると読み上げも空になる。
- background と character は assets/antarctic.png のような相対パス。不要な欄は空のままでよい。
- note は任意の補足表示。se は空文字、pop、sparkle のいずれか。
- frame は出力先の連番を維持する。

| layout | 必要な画像 | 表示 |
| --- | --- | --- |
| title | background | タイトル画像のみ。text は読み上げ用 |
| dialogue | background、character | 背景、キャラクター、字幕 |
| photo | background | 全面画像、字幕 |
| black | character | 黒背景、キャラクター、字幕 |

キャラクターを表示する場合は style.json に配置設定がある researcher または professor を使用する。
