---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../../../plans/guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- アンブレラの整形・コミット文・秘密の検査は、ローカルの pre-commit だけで動き、CI には無い。キットとは別に、CI にも入れるかを決める（Step 1）。
- `plans` を導入した独立リポジトリでは、lint を呼ぶ設定が漏れやすい。`plans` の導入後の案内に足すかを決める（Step 1）。
- 公開の `main` の `plans` は 2.1.0 で、手元の 2.3.0 はまだ出ていない。GitHub を source にする導入先には、`main` へ入るまで届かない（Step 2）。

## 完了記録
