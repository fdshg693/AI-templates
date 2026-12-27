---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../../../plans/guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- アンブレラの整形・コミット文・秘密の検査は、ローカルの pre-commit だけで動き、CI には無い。キットとは別に、CI にも入れるかを決める（Step 1）。
- `plans` を導入した独立リポジトリでは、lint を呼ぶ設定が漏れやすい。`plans` の導入後の案内に足すかを決める（Step 1）。
- 公開の `main` の `plans` は 2.1.0 で、手元の 2.3.0 はまだ出ていない。GitHub を source にする導入先には、`main` へ入るまで届かない（Step 2）。
- キットの導入を試して、`plans`・`decisions` 自体の気になる点が 3 つ見つかった。直すかを決める（Step 4）。
  - `decisions/AGENTS.md` が、導入先に無い `applied-quiz` に触れている。
  - `plans` は `review` の出力先 `temp/` をコミットしないと書くが、`.gitignore` に足す案内が無い（キットの `.gitignore` には足した）。
  - `plans` の lint が、完了を報告する前でも、最後のステップが `paused` なら「報告済み」と表示する。
- アンブレラの CI の `repo-kits` ジョブは、GitHub 上でまだ動かしていない。必須のチェックにはしていない（Step 4）。
- `terraform-checks` は Windows で動かしていない。`just` のレシピに `sh` が要る（Step 7）。
- 既存に入れたときの CI の例は、コマンドだけを手元で試した。GitHub Actions ではまだ動かしていない（Step 7）。
- `agent-log-archive` の provider の lock は 1 つの OS の分しか無く、ほかの OS では、lock を変えない `init` の後の `validate` が落ちる。部品を入れない場合も、`terraform providers lock` で足すかを決める（Step 5）。
- `skill-tools templates update` は、major を保留したときも終了コード 0 を返す。更新を自動化するなら、終了コードでは保留に気づけない（Step 5）。

## 完了記録
