# テンプレート集の作業規約

- テンプレート本体の編集は [core/AGENTS.md](core/AGENTS.md) に従う。
- スターターの編集は [starter/AGENTS.md](starter/AGENTS.md) に従う。
- 利用者から見たテンプレートの動作を変えたら、同じ変更で `usecases/` の記録も直す（記録があるテンプレートだけ）。記録を足すとき、次に改善する所を選ぶときも、[usecases/AGENTS.md](usecases/AGENTS.md) に従う。

## このフォルダだけを開いたとき

アンブレラ（fdshg693/AI）の `templates/` として clone されている前提。共通の手順（Junction・フックの作り方、`_umbrella/` の扱い、2 段階コミット）は [repo-layout](../maintenance/docs/repo-layout.md#サブモジュールを単体で開く)。

- このリポジトリが変更の中心になるプランは `plans/` に書き、[plans/AGENTS.md](plans/AGENTS.md) の運用に従う。テンプレートとしての plans の正本は `core/plans/` で、別物。
- `core/threads/planning` は `core/plans` への Junction で、アンブレラのルートで `just links-sync` を実行すると作られる。単体で clone した場合は `uv run core/threads/link_plans.py` を 1 回実行する。
