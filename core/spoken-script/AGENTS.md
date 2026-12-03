# 読み上げ台本テンプレートの作業規約

- 書式・抽出契約の正本は [guides/format.md](guides/format.md)。導入時に書き換える箇所は [guides/adopting.md](guides/adopting.md) に置く。
- 書式を変える場合は、ガイド、雛形、記入例、検証・抽出 CLI を合わせて更新する。
- `references/` は導入先と同じ構造に保つ。その中の `AGENTS.md` と `CLAUDE.md` は導入先向けの成果物。リンクはコピー後も参照できるパスを使う。
- `references/` を編集したら、そのディレクトリで `uv run tools/script.py validate scripts` と `uv run tools/script.py extract scripts/example.md` を実行する。
