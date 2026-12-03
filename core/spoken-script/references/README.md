# 読み上げ台本

[雛形](templates/script.md)を `scripts/` にコピーし、話者と発話を記入します。`scripts/` 以下の記入例を使って、リポジトリルートで検証と抽出を試せます。次のコマンドのパスは、実際の台本に合わせてください。CLI の実行には Python 3.11 以上と uv が必要です。

```sh
uv run tools/script.py validate scripts
uv run tools/script.py extract "scripts/台本のファイル名.md"
```

コレクションを運用する場合は、設定 YAML の `collections` にコレクションIDをキーとして登録します。台本に `collection_id` を書き、`scripts/<collection-id>/` 以下へ保存します。

```sh
uv run tools/script.py validate scripts --config collections.yaml --root scripts
```
