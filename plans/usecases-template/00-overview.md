---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-mvp: done
  02-confirm-direction: done
  03-dogfood-templates: done
  04-build-core: done
  05-trial-external: done
  06-reflect-feedback: in-progress
  99-wrap-up: todo
---

# ユースケース可視化テンプレート 実装プラン - 概要

## 要件

- Web アプリ・CLI ツール・テンプレートなど、利用者がいるものについて、ユースケースのパターン・重要度・対応度を分けて記録するテンプレート `usecases` を作る。
- 記録を見れば、今の良し悪しと、次に改善する所が分かる。
- 機能表は持たない。機能表は別にあるか、無いまま運用されている前提で、ユースケースを中心にまとめる。
- 今の状態（ASIS）だけを書く。対応度などの変化の記録は残さない。書くことを減らし、正確さを保つため。
- ドッグフードを 2 回行う。1 回目はこのリポジトリのテンプレート自身、2 回目は外部のリポジトリ（ユーザーが自分で指示を出して適用し、フィードバックを返す）。

## 実装ステップ

1. [01-mvp.md](01-mvp.md) — テンプレート `plans` を題材に、最小の書式で記録を 1 つ作る
2. [02-confirm-direction.md](02-confirm-direction.md) — 記録の実物を見せ、ユーザーに方向性を確認する
3. [03-dogfood-templates.md](03-dogfood-templates.md) — このリポジトリのテンプレートで、記録・改善の選択・更新を一巡する。CLI 1 つでも記録だけ試す
4. [04-build-core.md](04-build-core.md) — `core/usecases/` に正式版を作り、試験的な 1.0.0 にする
5. [05-trial-external.md](05-trial-external.md) — ユーザーが外部のリポジトリに適用し、フィードバックを返す
6. [06-reflect-feedback.md](06-reflect-feedback.md) — フィードバックを反映し、「試験的」を外すか決める
7. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

順序は [template-create](../../.claude/skills/template-create/SKILL.md) の 4 段階（MVP → 方向性の確認 → ドッグフード → リファイン）に、外部での試用と反映を足したもの。

## 主要な決定事項

| 決定                                                                                            | 理由                                                                                                                                                                                                                                                                |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 既存テンプレートの拡張ではなく、新しく作る                                                      | 利用者の場面ごとに今の対応度を持つものが無い。`decisions` は判断の理由、`plans` は作業の手順、`knowledge-vault` は調査の蓄積で、どれも残す対象と更新のしかたが違う                                                                                                  |
| 名前と既定の導入先は `usecases`                                                                 | 中身がそのまま分かる                                                                                                                                                                                                                                                |
| 外部での試用は、`core/` に正式版を置いた後に行う                                                | 導入手順も含めて試すため。版に `-beta` は付けられないので（[VERSIONING.md](../../core/VERSIONING.md)）、`1.0.0` とし、選び方ガイド・README・`template.toml` の `description` に「（試験的）」と書く。先例は `kit-terraform-aws`                                     |
| このリポジトリの記録は、ルートの `usecases/` に置く。ガイドはコピーせず `core/usecases/` を読む | ルールの写しを増やさないため。`plans/` と同じ形。長期の実利用は `experiments/cases/` に置く決まりだが、これは試用の記録ではなく、このリポジトリ自身の現状なので、テンプレートの変更と同じコミットで直せる所に置く。コミットして残すことは Step 2 でユーザーが決めた |
| [agent-mailbox のユースケース集](../../../tools/agent-mailbox/usecases/README.md)は移行しない   | 困りごとから対処を引く利用者向けの文書で、重要度も対応度も持たず、目的が違う。書式の参考にだけ使う。「予定」「候補」の区分は、実装のたびに書き直しが要るので引き継がない                                                                                            |
| 書式は Step 1 で変えた版を使う。Step 2 で了承済みで、Step 3 の結果で直す                        | 分け方と軸の値がこのテンプレートの中心で、実物が無いと良し悪しを判断できないため                                                                                                                                                                                    |

## 変更/新規ファイル一覧

### 新規

- `core/usecases/` — `AGENTS.md`・`CLAUDE.md`・`README.md`・`template.toml`・`CHANGELOG.md`・`guides/`・`references/`・`lint_usecases.py`
- `core/tests/test_lint_usecases.py`
- `usecases/` — このリポジトリの記録

### 変更

- `core/README.md` — 選び方ガイド
- `AGENTS.md`・`README.md`（ルート） — `usecases/` への導線
- アンブレラの `maintenance/docs/repo-layout.md` — `templates/` の説明に `usecases/` を足す
- `core/knowledge-vault/` とそのスターター（Step 3 で 1.1.0 にした）
- アンブレラの `.prettierignore` — 記録と見本を整形から外す（Step 6）

コミットしないもの: `temp/usecases-mvp/`・`temp/usecases-dogfood/`

## ルール更新ポイント

- `core/usecases/guides/`（Step 4, 新規）: 書式・重要度と対応度の値・更新の手順の正本
- `core/README.md`（Step 4）: 使い分け
- ルートの `AGENTS.md`（Step 4）: テンプレートの対応度が変わる変更をしたら、同じ変更で `usecases/` も直すこと
- アンブレラの `maintenance/docs/repo-layout.md`（Step 4）: `usecases/` を置く理由と範囲

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。Step 3 の利用者役だけサブエージェントに任せる。
- **ユーザーを待つ所**: Step 2（方向性の確認）と Step 5（外部での試用）。Step 2 の了承までは Step 3 に進まない。
