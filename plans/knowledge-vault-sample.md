---
type: Plan
status: implementing-in-progress
steps:
  fix-sample: done
  wrap-up: paused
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

- 変更: `templates/core/knowledge-vault/references/vault/scopes/personal/entities/acme-notes/index.md` — `action_type` を `waiting` にし、`status_note`・`next_action`・`updated_at`・本文を「運営に問い合わせて回答待ち」に合わせる。日付はサンプルの基準日 2026-10-20 以前にする
- 変更（生成）: `templates/core/knowledge-vault/references/vault/scopes/personal/dashboard.md` — `build_dashboard.py --all --today 2026-10-20` で作り直す
- 変更: `templates/core/knowledge-vault/AGENTS.md` — サンプルの日付の説明に、`--today` 無しでも通る形を保つことを足す（導入先には届かない）
- 変更: `templates/core/knowledge-vault/template.toml`・`CHANGELOG.md` — patch を上げる

## 決定事項・注意点

- サンプルは `action_type: waiting`（運営の回答待ち）に変え、`next_due` は 2026-10-25 のまま残す。`waiting` は期限切れの警告の対象外なので、日付が過ぎても再発しない。期限の書き方の見本も残る。
- 採らなかった案: 遠い日付（2099 年など）は、期限の見本として不自然で、まねされると困る。`none` にして期限を消すと、次の行動の見本が減る。
- 代わりに `action_required` の記入例はサンプルから無くなる。意味は `guides/04-lifecycle.md` の表と `schema.py` にあり、記入例はスターター（`starter/knowledge-vault-daily-life`）に残る。期限付きのサンプルが work・personal とも `waiting` になることは許容する。
- スターターも `--today` 無しでは期限切れの警告が 6 件出る。スターターは 2026-10-20 時点の状態として `--today` を付けて検査すると `STARTER.md` に明記してあるので、対象にしない。
- ダッシュボードの同期漏れは `validate.py` では分からない。`build_dashboard.py` をもう一度実行して差分が出ないことで確かめる。
- `core/idea-exploration/tests` の Windows でのエラーは対象にしない。`5db21db`（2026-12-23）で `encoding="utf-8"` を足して修正済み。

## ルール更新ポイント

- `templates/core/knowledge-vault/AGENTS.md`（既存への追記）: サンプルの期限は、`--today` 無しの `validate.py --strict` でも警告にならない形で書く。

## 進め方

- **実行主体**: メイン。どの端末でもよい。
- 検証: サンプル入りの knowledge-vault で `validate.py --strict` が 0 で終わり、`check_template_versions.py --staged`・`gen_schema_doc.py --check`・`check_starters.py` が通る。`--today 2026-10-20` でも 0 で終わる。終わったら `__pycache__/` を消す。

## 報告事項

- [x] `guides/04-lifecycle.md` と `references/vault/AGENTS.md` は「期限切れは検証が警告する」とだけ書いていて、`waiting` が対象外であることに触れていない（プランレビュー） → 報告のみ

手順: [完了後の後片付け](../../plans/guides/plan-execution.md#完了後の後片付け最後のステップ)

## 完了記録

- **完了範囲**: 個人用の Acme Notes を `waiting` に変え、ダッシュボードを作り直し、版を 1.0.1 に上げた。
- **検証結果**: `validate.py --strict` は、`--today` 無し・2026-10-20・2030-01-01 のどれでも 0 で終わった。`gen_schema_doc.py --check`・`check_starters.py`・`check_template_versions.py --staged` も通り、ダッシュボードの再生成で差分は出なかった。
- **計画との差分**: 差分なし。
