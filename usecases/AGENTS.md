# `usecases/` の入口

このリポジトリのテンプレートが、利用者の目的に今どこまで応えているかの記録。書き方と見直し方の正本は [core/usecases/AGENTS.md](../core/usecases/AGENTS.md)。記録を書く・直す前と、次の改善を選ぶ前に読み、場面に応じてそこから `guides/` へ進む。ルールはここに書き足さない。

- 件数と改善の候補は [OVERVIEW.md](OVERVIEW.md)（生成物）、中身は対象ごとのファイルにある。
- 正本のコマンドは、このリポジトリのルートで次のように読み替える。pre-commit と CI では動かないので、記録を直したら手で実行する。

  ```bash
  uv run core/usecases/lint_usecases.py usecases --write   # 一覧を作り直して検査
  ```
