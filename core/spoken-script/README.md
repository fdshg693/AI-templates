# 読み上げ台本テンプレート

独り語り、対談、解説の原稿を1本ずつ Markdown で保存し、音声化ツールに話者と発話を渡すためのテンプレートです。所属を管理する場合は、任意のコレクション設定で台本の保存先を検証できます。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 前提と限界

台本を Markdown で管理し、抽出した JSON を読み込める音声化ツールを用意します。音声化や台本の分類が不要な下書きでは、話者や発話の書式を整える手間がかかります。

音声化に [azspeech](https://github.com/fdshg693/AI-tools/tree/main/azspeech) を使うなら、一緒に入る `azspeech-cli` スキルで台本を渡せます。ツールの導入と Azure Speech のキーは別に用意します。

- [書式と JSON の仕様](guides/format.md)
- [導入手順](guides/adopting.md)
- [コピー用ファイル一式](references/)
- [適用例 spoken-script-personal-podcast](../../starter/spoken-script-personal-podcast/STARTER.md)
