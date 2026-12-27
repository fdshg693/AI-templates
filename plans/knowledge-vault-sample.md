---
type: Plan
status: planning-breakdown
steps:
  fix-sample: todo
  wrap-up: todo
---

# knowledge-vault サンプルの期限切れの修正 実装プラン

移動元: アンブレラの `plans/windows-tests-and-vault-sample.md`（`6a9a128` まで）を分割したもの

テンプレートの配布を実装している間（2026-12-23）に見つかった、以前からある問題を直す。

## やること

- サンプルを消さずに `validate.py --strict` を実行しても、終了コード 0 になるようにする。今は `next_due`（2026-10-25）が過ぎている警告 1 件で 1 になる（2026-12-26 に再現）。

## 読むべきファイル・実行推奨Grep

**サンプルの直し方を決めるため（優先度: 高）**

- 読む: `templates/core/knowledge-vault/references/tools/vault/vaultlib.py` — 期限切れを警告する条件（`action_type` が `action_required` か `scheduled` で、状態が活動中）
- 読む: `templates/core/VERSIONING.md` — 版と CHANGELOG の上げ方

## 触るファイル

- 変更: `templates/core/knowledge-vault/references/vault/scopes/personal/entities/acme-notes/index.md` — 期限切れにならない形
- 変更: `templates/core/knowledge-vault/template.toml`・`CHANGELOG.md` — patch を上げる

## 決定事項・注意点

- 未決定: サンプルの直し方。日付を先へ延ばすだけでは、いずれまた期限切れになる。`action_type` を変えるか、十分に遠い日付にするかを、期限の書き方の見本として残るかで決める。
- サンプルの `index.md` を変えると、生成されたダッシュボードなどの派生文書も同期が要る場合がある。`validate.py` の警告で確かめる。
- `core/idea-exploration/tests` の Windows でのエラーは対象にしない。`5db21db`（2026-12-23）で `encoding="utf-8"` を足して修正済み。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。どの端末でもよい。
- 着手する前に、サンプルの直し方を決め、[plan-writing.md](../../plans/guides/plan-writing.md) のプランレビューを 1 回受けて `ready` にする。
- 検証: サンプル入りの knowledge-vault で `validate.py --strict` が 0 で終わり、`check_template_versions.py` が通る。

## 報告事項

## 完了記録
