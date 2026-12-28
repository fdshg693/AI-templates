---
type: Plan Step
---

# Step 4: 正式版を作る

> [00-overview.md](00-overview.md) の続き。

## やること

Step 3 で確かめた書式と手順（`temp/usecases-dogfood/`。無ければ [progress/03-dogfood.md](progress/03-dogfood.md) の写し）を `core/usecases/` に移し、導入できる形（1.0.0、試験的）にする。空のフォルダへ導入して、代表の操作をもう一度通す。このリポジトリの記録も `usecases/` に置く。

## 読むべきファイル・実行推奨Grep

**作り方と完了条件（優先度: 高）**

- `.claude/skills/template-create/SKILL.md` の「4. リファインして、導入まで再検証する」
- `core/AGENTS.md`・`core/VERSIONING.md`
- `.claude/skills/template-review/SKILL.md` の評価基準（目標は全項目 A）

**構成と lint の参考（優先度: 中）**

- `core/decisions/` — ガイドと記入例の量、`template.toml`
- `core/practice-review/` — 記録から一覧を生成して検査する先例
- `core/tests/test_lint_plans.py` — lint のテストの書き方

## 触るファイル

### 新規

- `core/usecases/` — `scaffold_template.py` で雛形を作る。ガイドは「書く」（`recording`）と「見直す・次の改善を選ぶ」（`reviewing`）の 2 つから始める
- `core/usecases/references/` — 架空の題材で、対象のファイル 1〜2 個と一覧。5 種の対応度がすべて出るようにする
- `core/tests/test_lint_usecases.py`
- `usecases/` — 入口の `AGENTS.md`・`CLAUDE.md`、Step 3 の記録、一覧

### 変更

- `core/README.md` — 「場面から選ぶ」、記録系の表（「（試験的）」を付ける）、系統をまたぐ使い分け
- ルートの `AGENTS.md`・`README.md`
- アンブレラの `maintenance/docs/repo-layout.md`（アンブレラ側のコミット）

## 決定事項・注意点／落とし穴

- **lint が見るもの**: 表の列、重要度と対応度の値、値ごとに要る記入（`一部`・`未対応` の不足、`対象外` の理由、`十分`・`一部`・`未対応` の根拠）、見出しの重複、一覧のずれ。一覧の生成も同じスクリプトのオプションにする。書かれた対応度が正しいかは検査できないので、README の「前提と限界」に書く。
- **`根拠` からのリンク**: `usecases/` の外（コードやテスト）を指すことが多い。雛形の lint はフォルダの外へのリンクをエラーにするので、存在するなら許すように変える。
- **自動の検査**: このリポジトリの `usecases/` は、当面は手で lint を流す。pre-commit と CI に足すのはアンブレラ側の変更になるので、記録を使い続けると決まってから、要れば別のプランにする。
- **記入例の題材**: Web アプリか CLI にする。テンプレートを題材にすると、導入先の多くと形が合わない。
- **整形**: 導入先やこのリポジトリの Prettier が表の桁をそろえる。区切り行のハイフンの数も変わるので、一覧はセルの値どうしで比べ、空白と区切り行の差を無視する。そうしないと、整形のたびに「ずれ」になる。
- **改善の選び方**: ガイドには、まず重要度 `高` の `未対応`・`一部`、次に `高` の `未確認`（先に確かめる）、という見る順だけを書く。並び順は目安とし、絞った後は対象のファイルの `重要度の理由` と `根拠` を読んで決めるよう書く。Step 3 で、一覧だけでは順番を決められなかったため。点数の計算はしない。根拠の無い細かい順位が付くため。
- **計画との連携**: `plans` があればそこへ渡すが、無くても手順が終わるように書く。`[bundle]` と `[[includes]]` は使わない。
- **更新のきっかけ**: `after_install` で、導入先のルートの `AGENTS.md` に「利用者から見た動作を変えたら、同じ変更で `usecases/` を直す」と 1 行足すよう案内する。これが無いと ASIS が古くなる。
- **移す記録**: Step 3 の 6 対象のうち、`textgraph` は別のリポジトリの道具なので `usecases/` に移さない。`knowledge-vault` の記録は 1.1.0 の内容になっている。
- **スターターは作らない**: 積み重なった状態の例は、ルートの `usecases/` で足りる。
- `usecases/` の `AGENTS.md` には、`core/usecases/` への案内と lint のコマンドだけを書く。

## 実行中に判明した変更

- 一覧は、導入の直後に `--write` で空のものを作る。配ると更新のときに衝突し、無いと検査が落ちるため。`--write` は、記録に誤りがある間は一覧を書かない。
- lint は、`十分` の `足りないこと` が「なし」か、`未確認` に確かめていないことが書いてあるかも見る。日付は警告にした。
- 記入例は対象 1 つと一覧にした。2 つ目を足しても、書き方の違いが増えないため。
- 空のリポジトリに `skill-tools` で導入し、小さな CLI を題材に、記録・改善の選択・修正・更新を通した。更新は記録 1 行と一覧 2 行で済み、一覧の作り直し忘れと、値を書き換えた不正な行は lint が止めた。ガイドを直す所は出なかった。
- `usecases/` の 5 対象の件数と候補は、Step 3 で手で書いた一覧と一致した。

## ルール更新ポイント

- [概要](00-overview.md#ルール更新ポイント)のとおり。すべてこのステップで行う。

## 作業単位

- [x] `core/usecases/` 一式・lint のテスト・選び方ガイドを作り、実験用フォルダに導入して代表の操作をやり直し、template-review の指摘まで直してからコミットする（1.0.0 をコミットした後に直すと版を上げないと検査が落ち、ガイドへの登録が無くても落ちるため）
- [x] このリポジトリの記録と導線を足す
- [x] アンブレラの `repo-layout.md` を直し、ポインタを更新する

完了条件は、次がすべて通ること。

```bash
uv run core/usecases/lint_usecases.py --examples core/usecases/references
uv run .claude/skills/template-review/scripts/inspect_template.py core/usecases
uv run core/check_readmes.py
uv run core/check_template_versions.py
uv run python -m unittest discover -s core/tests
uv run core/usecases/lint_usecases.py usecases
```

## 進め方

- **実行主体**: メインエージェント。lint は、テストを先に書く。
