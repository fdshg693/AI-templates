---
type: Plan Step
---

# Step 7: 既存のリポジトリに対応する

> [00-overview.md](00-overview.md) の続き。Step 5 より先に行う。根拠の実測は [progress/07-existing-gaps.md](progress/07-existing-gaps.md)。

## やること

既にあるリポジトリか、その中の 1 フォルダに検査を入れ、キットとの差分を一覧で見て、1 つずつ合わせられるようにする。

## 読むべきファイル

- 優先: [progress/07-existing-gaps.md](progress/07-existing-gaps.md) — 今のキットを既存のフォルダに入れた結果と、切り出しの試行
- 優先: `core/kit-terraform-aws/references/.kit/` の `check.py`・`kit.just`・`rules.md` — 切り出す中身
- 優先: [core/check_kits.py](../../core/check_kits.py) — 違反の例（`CASES`）と、検査コマンドを CI から読み取る作り
- [core/VERSIONING.md](../../core/VERSIONING.md)・[core/AGENTS.md](../../core/AGENTS.md#キット) — `includes`、版の上げ方、キットの決まり
- `infra` の `lefthook.yml`、アンブレラの `maintenance/lefthook/submodule.yml` — サブフォルダの検査をつなぐ相手

## 触るファイル

- 新規 `core/terraform-checks/` — `template.toml`（`install_to = ".kit"`）、`README.md`・`AGENTS.md`・`CLAUDE.md`・`CHANGELOG.md`、`guides/adopt.md`（差分を見つけて合わせる手順）、`references/`（今の `.kit/` の中身）
- 変更 `core/kit-terraform-aws/` — `.kit/` を外して `[[includes]]` で参照する。`guides/`、`README.md`、`AGENTS.md`（`references/.kit/` を指すパス）、`protect-generated.json`、版と `CHANGELOG.md`
- 変更 `core/check_kits.py`・`core/tests/test_check_kits.py`
- 変更 `core/README.md`・`core/AGENTS.md`・`core/VERSIONING.md`
- 変更 `.claude/skills/template-create/SKILL.md`・`.claude/skills/template-review/SKILL.md`
- 変更（アンブレラ）`maintenance/docs/ci-policy.md`（`repo-kits` ジョブの説明）、`.prettierignore`・`pyproject.toml`（整形の対象から `.kit/` を外す）

## 決定事項・注意点／落とし穴

### 部品の切り出し

- `includes` の `to` に `.` は使えないが、`.kit` なら使える。上流が持つ検査はもともと `.kit/` にまとまっているので、フォルダごと部品にする。ワークフローと、導入先が書き換えるファイルはキットに残す。
- `check.py` が照合するファイルは、導入の記録から決める。`terraform-checks` の記録は常に求める。`kit-terraform-aws` の記録があれば、ワークフロー・`plans`・`decisions` も今までどおり求める。プランと設計判断の lint（`kit-records` にまとめた）も同じ条件で動かす。
- キットの記録だけが消えると、検査が黙って減る。`kit-check.yml` があるのにキットの記録が無ければ落とす。
- `kit-setup` は、lock の作成（`kit-lock`）と pre-commit の導入（`kit-hooks`）に分ける。`lefthook install` は、設定の無いリポジトリでは Git のルートに `lefthook.yml` を新しく作るため、既存のリポジトリでは使う方を選べるようにする。
- `rules.md` の `plans/`・`decisions/` に関する行は、キットで入れたときだけの規約と分かるように書く。「構成はルートに 1 つだけ」「参照していないモジュールは検査されない」も、新しい判定に合わせて直す。
- キットを入れたリポジトリはまだ無いので、移行の手順は要らない。版の上げ幅は `VERSIONING.md` に従って決める。

### 構成の場所

- 今の検査は、構成がルートに 1 つある前提。既存のフォルダに入れると、キットが置いたダミーの `main.tf` だけを検証し、`terraform/` の本物を見ないまま通りうる。
- 追跡している `.tf` があり、ほかの構成から `source = "./…"`・`"../…"` で参照されていないフォルダを、すべて構成とみなす。それぞれに provider の lock の追跡を求め、`init` と `validate` を行う。どこからも参照されていないモジュールは、lock が無いことで落ちる。今は README に「検査されない」と書いてある限界も無くなる。
- 構成が 1 つも無ければ落とす。
- 参照は文字列で見つけるので、モジュールでない `source = "../…"` を参照と取り違えうる。`init` が実際に読み込んだフォルダの一覧（`modules.json`）と照合し、どの構成にも読まれなかった `.tf` のフォルダがあれば落とす。
- 検出と繰り返しは Python に置き、`kit.just` からは 1 行で呼ぶ。`kit.just` に Windows 用のシェルを設定すると、導入先の `justfile` の `set windows-shell` と重複してエラーになるため。

### 整形の検査

- **追跡しているファイルだけを `terraform fmt` に渡す。** 今の `fmt -check -diff -recursive` は、無視されている `terraform.tfvars` も読み、整形が崩れていれば値を差分に表示する。空のリポジトリでは起きないが、既存のフォルダには本物の値がある。
- 無視された `*.tfvars` の整形が崩れていても落ちず、値も出ないことをテストする。
- provider の lock は `windows_amd64` の分も作る。`infra` は Windows の端末でもコミットするため。今の `skill-tools-telemetry` の lock は 3 つの OS に対応済み。

### `.gitignore`

- 行の有無ではなく、追跡されうるかで判定する（`git check-ignore`）。導入先のフォルダの直下と、構成のフォルダごとに、代表のファイル名を試す。親フォルダの `.gitignore` で足りていれば、同じ行を足させない。
- 端末の設定（`core.excludesFile`・`.git/info/exclude`）は判定に入れない。ほかの端末と CI では効かないため。`-v --no-index` で出典を見て、出典が `.gitignore` で、パターンが `!` で始まらないものだけを合格とする（`-v` は打ち消しの行でも終了コード 0 を返す）。

### 入れる場所とつなぎ

| 入れ方                 | つなぎを持つ側                               | `check.py` が見るもの                                                      |
| ---------------------- | -------------------------------------------- | -------------------------------------------------------------------------- |
| キット（新規）         | キット。ワークフローも配る                   | 今までどおり                                                               |
| 部品だけ、Git のルート | 導入先。lefthook は `extends`、CI は例を写す | `lefthook.yml` の `extends` と、検査を呼ぶワークフローの有無               |
| 部品だけ、サブフォルダ | 導入先。Git のルートに置く                   | Git のルートの `lefthook.yml` とワークフローが、このフォルダの検査を呼ぶか |

- Git のルートでない場所では、そこに置いた `lefthook.yml` と `.github/workflows/` は動かない。`guides/adopt.md` に、ルート用とサブフォルダ用の、写して使う例を載せる。
  - lefthook: `root: <フォルダ>/` を付けたジョブから `.kit/check.py`・`kit-check`・`check-local` を呼ぶ。そのフォルダに変更が無いコミットでは動かないことを確認済み。
  - CI: `working-directory` を付けて同じ 3 つを呼ぶ。`uses:` のステップには効かないので、`mise-action` には入力の `working_directory` を渡す。新しい版の通知も同じ形にする。
- つなぎの検査は文字列の照合なので、意図的な回避までは防げない。Git のルートのファイルだけを変えるコミットでは、`root:` 付きのジョブが飛ばされるので、つなぎを外しても pre-commit では止まらない。CI か、そのフォルダの次のコミットで気づく。この限界を README に書く。
- linked worktree の pre-commit では、Git が渡す `GIT_DIR` のために、サブフォルダが作業ツリーのルートとみなされる（`git ls-files` が全体を返し、親の `.gitignore` が見えない）。`check.py` が呼ぶ git から `GIT_DIR` だけを外し、`GIT_INDEX_FILE` は残す。
- アンブレラの整形は検査の後に動き、ファイルを書き換えてステージする。今の `.kit/` は変わらないが、将来の版で変わると配布元とずれるので、整形の対象から外す。

### 差分の一覧

- `kit-gaps` を足す。`kit-check` と違い、最初の失敗で止まらずに全部の検査を行い、規約ごとに「合っている・違う・直し方」を出す。導入先の `justfile` を直す前から、`.kit/kit.just` を直接呼んで使える。
- 見つけた差分は、`guides/adopt.md` で次のどれかに振り分ける。迷ったら上を選ぶ。

  | 扱い             | 選ぶとき                                                                         |
  | ---------------- | -------------------------------------------------------------------------------- |
  | 導入先を合わせる | 既定。`.gitignore` の行、`justfile` の読み込み、整形など                         |
  | キットを直す     | 導入先の形にも理由があり、ほかの既存リポジトリでも起きる                         |
  | 入れない         | 規約そのものが合わない。検査に例外の設定は作らず、そのフォルダには部品を入れない |

- 本番のリソースがある前提で書く。構成の移動や `.tf` の書き換えは、合わせる作業に含めない。整形で `.tf` が変わるときは、`plan` に差分が出ないことを確かめてから取り込む。

### テスト

- `check_kits.py` に、既存のリポジトリを模した例を、ルートに入れる形とサブフォルダに入れる形の 2 つ足す。後者は、Git のルートの下に `svc/terraform/`（構成）と、書きかけの `justfile`・`.gitignore` を持つフォルダを置く。
- 部品はワークフローを配らないので、流すコマンドは `guides/adopt.md` に載せる CI と lefthook の例から読む。写して使う例そのものもテストできる。
- 確かめること: 合わせる前は `kit-gaps` が用意した差分をすべて出す。合わせた後は通る。そこから規約を破ると落ちる。少なくとも、`svc/terraform/` の無効な参照、2 つ目の構成の lock 漏れ、参照されないモジュール、Git のルートのつなぎを外した場合を入れる。linked worktree からのコミットが正しく判定されることも確かめる。
- 今ある 25 件の例は残す。`no-root-configuration` は新しい判定に合わせて直す。
- ジョブの制限時間は 15 分。新しい例も並列で流し、長くなりすぎないようにする。

## 計画との差分

- S3 の backend を初期化済みのフォルダでは、`init -backend=false` も AWS の認証を求めて落ちる（Terraform 1.17.3 で確認）。普段 `plan` を使う端末で pre-commit が通らなくなるので、検査は `TF_DATA_DIR` を `.terraform/kit-check` に分ける。provider をもう 1 組置く分、ディスクを使う。
- `kit-lock` だけは、まだ `git add` していない `.tf` も対象にする。導入直後の `just setup` はステージの前に動くため。
- `infra` の clone での試行は、`.tf` と lock を変えずに通った。コミットは約 3 秒（provider の取得後）。手順書は、`piped: true` が既存の `parallel: true` と衝突しうること、lefthook の版の書き場所、`AGENTS.md` の置き場所などを直した。
- 部品とキットは、作業単位ごとでなく試行の後にまとめてコミットする。途中でコミットすると、`check_template_versions.py --staged` が、まだ配っていない部品の版を上げるよう求めるため。

## ルール更新ポイント

- `core/AGENTS.md`: 新規用のキットと部品の分け方（検査の正本は部品に置く）、既存を模した例も `check_kits.py` で流すこと
- `core/README.md`: 入口の使い分け。新しく始めるなら `kit-terraform-aws`、既にあるなら `terraform-checks`。「複数の Terraform 構成を持つリポジトリは対象外」を消す
- `core/VERSIONING.md`: 検査を厳しくする変更を major とする規則を、部品にも当てる
- `template-create`・`template-review`: キットの基準のうち、部品にも当てるもの

## 作業単位

- [x] `terraform-checks` を切り出し、`kit-terraform-aws` から参照する。`check_readmes.py` が通る最小の README と、`core/README.md` の一覧の行も入れる。今ある例がすべて通る
- [x] 構成の自動検出、追跡ファイルだけの `fmt`、`.gitignore` の新しい判定を入れ、例を足す
- [x] つなぎの検査と `kit-gaps`、つなぎの例を載せた `guides/adopt.md` を入れ、既存を模した例を足す
- [x] `guides/adopt.md` の残りと README・規則・スキルを書き、アンブレラの説明と整形の対象を直す
- [x] `infra` の使い捨ての clone で `guides/adopt.md` だけを渡したサブエージェントに合わせさせ、詰まった所を直す

## 進め方

- **実行主体**: メインエージェント。最後の試行のサブエージェントには、このプランと経緯を渡さない。
- 配布の一覧には `core/` に置いた時点で載る。Step 5 が終わるまで、`description` と README に試験的と書く。
