# 読み上げ台本の作成手順

1. 題材と話者を決め、[雛形](templates/script.md)を `scripts/` に新しい名前でコピーする。台本は1本につき1ファイルとし、既存のファイルを上書きしない。
2. Frontmatter のタイトル、言語、話者一覧を埋める。各発話は `## Script` 内の `### <話者ID>` の下に平文で書く。話者IDは frontmatter に登録したものを使い、同じ人の発話でも区切りたい箇所には新しい見出しを置く。
3. 出典や執筆メモは別の H2 見出しの下に置く。`scripts/` 以下の記入例を参照できる。
4. コレクション設定がある場合は、登録済みIDを `collection_id` に書き、`scripts/<collection-id>/` 以下へ保存する。
5. 保存先を `uv run tools/script.py validate <台本ファイル>` で検証する。コレクションを使う場合は `--config <設定YAML> --root scripts` も指定する。音声化工程へ渡すときは `uv run tools/script.py extract <台本ファイル>` で発話を取り出す。
