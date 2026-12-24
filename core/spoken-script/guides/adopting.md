# 導入手順

1. 導入先のリポジトリルートで `skill-tools templates install spoken-script` を実行する。skill-tools を使わないなら、[references/](../references/) の中身をルートにコピーする。既存の `README.md` や `AGENTS.md` は残るので、必要な記述を追記する。音声化に使う `azspeech-cli` スキルも一緒に入る（skill-tools 0.30.0 以降）。ほかの音声化ツールを使うなら `--no-deps` を付ける。更新のしかたと、整形ツールの対象から外す設定は[共通の手順](../../README.md#使い方)にある。
2. `templates/script.md` の初期言語、話者、メモ欄を運用に合わせる。書式を変える場合は [書式ガイド](format.md) と CLI の検証・抽出も合わせて更新する。
3. `scripts/example.md` を確認してから、運用に合う見本に差し替える。
4. 導入先のルートで `uv run tools/script.py validate scripts` と `uv run tools/script.py extract scripts/example.md` を実行する。記入例を差し替えた場合は抽出コマンドのパスも合わせる。Python 3.11 以上と uv を使う。依存取得後は `uv run --offline` でも実行できる。

## コレクション運用を有効にする

導入先のルートに、例えば次の内容で `collections.yaml` を作る。

```yaml
default_collection: field-notes
collections:
  field-notes:
    name: フィールドノート
  interviews:
    name: インタビュー
```

`scripts/example.md` を `scripts/field-notes/example.md` に移し、frontmatter に `collection_id: field-notes` を追加する。新規作成用の雛形にも `collection_id` を加え、作成時に所属するIDを記入する。導入先の `README.md` と `AGENTS.md` に設定ファイル名、保存先、検証コマンドを記載する。

```sh
uv run tools/script.py validate scripts --config collections.yaml --root scripts
uv run tools/script.py extract scripts/field-notes/example.md
```
