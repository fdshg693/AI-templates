---
type: Plan Step
---

# Step 4: 1 つ目のキットを作る

> [00-overview.md](00-overview.md) の続き。**Step 3 の後に書き直す。** 以下は、Step 1 の前に案 A・Python の CLI を想定して書いた見込み（今の推奨は AWS/Terraform）。

## やること

キット本体と、空のリポジトリに導入して検査まで通すテストを作る。

## 読むべきファイル

- 優先: [core/VERSIONING.md](../../core/VERSIONING.md) — `template.toml` の書き方と、ファイルの 3 種
- 優先: [core/AGENTS.md](../../core/AGENTS.md) — `[bundle]` の部品が無いときの書き方、README の決まり
- 優先: [core/knowledge-vault/template.toml](../../core/knowledge-vault/template.toml) — ルートに置き、`source = "references"` と `seed` を使う例
- [core/threads/template.toml](../../core/threads/template.toml) — `[[includes]]` の例
- [starter/check_starters.py](../../starter/check_starters.py) — 導入した状態を検査する既存の仕組み。使い回せる部分を見る
- テンプレート作成用のスキル `template-create`・`template-review`（`.claude/skills/`）

## 触るファイル

- 新規 `core/kit-python-cli/` — `template.toml`、`README.md`、`AGENTS.md`、`CLAUDE.md`、`CHANGELOG.md`、`guides/`（導入後の書き換え手順）、`references/`（導入先のルートに置くもの一式）
- 新規 `core/check_kits.py`・`core/tests/test_check_kits.py` — 一時フォルダに導入し、検査が通ることと、規約違反で落ちることを確かめる。`core/tests/` には外部のツールが要らない単体テストだけを置く
- 変更 `core/README.md`・`core/AGENTS.md`・`core/VERSIONING.md`
- 変更 `.claude/skills/template-create/`・`.claude/skills/template-review/`
- 変更（アンブレラ）`maintenance/docs/repo-layout.md`、`.github/workflows/umbrella-check.yml`
- 変更（アンブレラ、版を月次の更新に入れる場合）`maintenance/scripts/check/check_versions.py`・`dependency_refresh_report.py`・`maintenance/docs/dependency-policy.md`（今は `templates/**` を除外している）

## 決定事項・注意点／落とし穴

- 試作で確かめた形に従う: 上流が持つ検査を CI と pre-commit から直接呼ぶ、`seed` に頼る規約は検査で確かめる、`skill-tools.yaml` は配らない（[Step 2](02-research-mechanisms.md#試して分かった制約とキット側での対処)）。
- Step 2 で未確認の、実際の GitHub Actions、Linux での `terraform init -lockfile=readonly`、CI への `skill-tools` の導入を確かめる。
- 含めるテンプレートの中身はキットに写さず、`[[includes]]` で参照する。写すと正本が 2 つになる。
- 検査の中身は上流が持つ `.kit/kit.just` の 1 か所に書き、`just check`・pre-commit・CI はそれを呼ぶ。別々に書くとずれる。
- 規約を厳しくして、通っていたコードが落ちるようになる変更は major にする。
- 言語とツールの版はアンブレラの `maintenance/docs/dependency-policy.md` に従う。キットの中の版が古くなるので、月次の更新の対象に入れるかを決める。
- `references/` に置く `AGENTS.md`・`pyproject.toml`・`justfile` を、このリポジトリ自身の設定としてツールが読まないかを確かめる。
- CI の既存のジョブは `core/tests/` を Python だけで実行し、`skill-tools`・`just`・`lefthook` を入れない。実際に導入するテストは別のジョブにする。
- キットの README の `## 前提と限界` には同梱するテンプレートの名前を書けない（`check_readmes.py` がエラーにする）。別の節に書く。
- `[[includes]]` で入るテンプレートの `next:` の案内は出ない。`plans` などへの導線は、キットのルートの `AGENTS.md` に最初から書く。
- `[bundle]` は `skill-tools` 1.0 で「試験的」に分類される候補で、仕様が変わりうる。
- フックは自動で動くコードなので、何が登録されるかと、入れない方法を README に書く。
- `core/` に置いた時点で配布の一覧に載る。試用が終わるまでは、`description` と README に試験的であることを書く。

## ルール更新ポイント

- `core/AGENTS.md`: キットの作り方（部品は参照する、規約には守らせる方法を添える、`check_kits.py` を実行する）
- `core/VERSIONING.md`: 規約を変えたときの上げ幅
- `core/README.md`: 一覧に「キット」の系統、選び方、言語に依存しないという説明の例外

## 作業単位

- [ ] Step 3 の後に決める（`templates` の変更とアンブレラの変更は別の項目にする）

## 進め方

- **実行主体**: メインエージェント。完成後、作った文脈を持たないサブエージェントに README だけを渡して導入させ、詰まった所を直す。
