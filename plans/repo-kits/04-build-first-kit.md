---
type: Plan Step
---

# Step 4: 1 つ目のキットを作る

> [00-overview.md](00-overview.md) の続き。規約と中身は [Step 3 の調査結果](03-decide-first-kit.md#調査結果)で確定した表に従う。

## やること

`core/kit-terraform-aws/` と、空のリポジトリに導入して検査まで通すテストを作る。

## 読むべきファイル

- 優先: [03-decide-first-kit.md](03-decide-first-kit.md#調査結果) — 規約の表と、入れるもの・持ち主の表
- 優先: [02-research-mechanisms.md](02-research-mechanisms.md#試して分かった制約とキット側での対処) — 試作で分かった制約
- 優先: [core/VERSIONING.md](../../core/VERSIONING.md)・[core/AGENTS.md](../../core/AGENTS.md) — `template.toml`、`[bundle]`、README の決まり
- 優先: 試作（アンブレラの `temp/repo-kits-step2/template/`。Git 管理外で、この端末にだけある。無ければ Step 2 の記録から作り直す）
- [core/knowledge-vault/template.toml](../../core/knowledge-vault/template.toml) — ルートに置き、`source = "references"` と `seed` を使う例
- [starter/check_starters.py](../../starter/check_starters.py) — 導入した状態を検査する既存の仕組み
- `template-create`・`template-review` スキル（`.claude/skills/`）。試作が MVP に当たり、方向性は Step 3 で確認済みなので、ドッグフードの段階から進める

## 触るファイル

- 新規 `core/kit-terraform-aws/` — `template.toml`、`README.md`、`AGENTS.md`、`CLAUDE.md`、`CHANGELOG.md`、`guides/`（導入と導入後の書き換え）、`references/`（導入先のルートに置くもの一式）
- 新規 `core/check_kits.py`・`core/tests/test_check_kits.py`
- 変更 `core/README.md`・`core/AGENTS.md`・`core/VERSIONING.md`
- 変更 `.claude/skills/template-create/SKILL.md`・`.claude/skills/template-review/SKILL.md`
- 変更（アンブレラ）`maintenance/docs/repo-layout.md`、`.github/workflows/umbrella-check.yml`
- 変更（アンブレラ、版の検査）`maintenance/scripts/check/check_versions.py` とそのテスト、`maintenance/docs/dependency-policy.md`

## 決定事項・注意点／落とし穴

### キット本体

- 検査の中身は `.kit/kit.just` の 1 か所に書く。pre-commit と CI はそれを直接呼び、続けて `just check-local` を呼ぶ。導入先の `justfile` の `check` は、手元で両方を呼ぶ入口にすぎない。
- 試作との違い: `skill-tools.yaml` は配らない。`mise.toml` の `latest` は具体的な版にし、CI の action の版も [依存の方針](../../../maintenance/docs/dependency-policy.md)に合わせる。
- 追跡を止めるファイル名には、試作の一覧に、保存した plan（`tfplan`・`*.tfplan`）と秘密鍵の `*.key` を足す。配る `.gitignore` と、必須の行の一覧にも同じものを足す。`*.example` は通す。
- 含めるテンプレートの中身は写さず、`[[includes]]` で参照する。`next:` の案内は出ないので、`plans`・`decisions` への導線はルートの `AGENTS.md` に最初から書く。リンクにせずバッククォートのパスで書く（`references/` に相手が無く、`textgraph` のリンク検査で止まるため）。
- `review` とフックが無くても手順が最後まで回るように書く。フックは自動で動くコードなので、何が登録されるかと、入れない方法を README に書く。
- 固有の規約は、`check-local` から外部の検査を呼ぶ例を架空の名前で `guides/` に示す。検査が無い環境では、飛ばしたことを出力する。
- 限界を README に書く: 秘密はファイル名でしか見ない。lock を書き換える、CI のファイルごと消すといった意図的な回避は止められない（後者は pre-commit があれば止まる）。

### 試作の検査にある穴（写すときに直す）

書き直した後のレビューで、試作を実際に動かして見つかった。3 つ目までは、違反しても検査が通る。それぞれ `check_kits.py` の違反の例にも入れる。

| 穴                                                                                              | 直し方                                                                                                                                                                       |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ルートに `.tf` が無いと `validate` が何も見ずに通る                                             | 構成はルートに 1 つだけを前提にし、ルートに `.tf` が無ければ落とす。子モジュールは、ルートから参照されていれば検査される。複数の構成を持つリポジトリは対象外と README に書く |
| provider の lock をコミットしなくても、手元にあれば通る                                         | `.terraform.lock.hcl` が追跡されているかを `check.py` で見る。違反の例は、消すのではなく追跡を外して作る                                                                     |
| 読み込みの行がコメントに残っているだけで通る。`plans`・`decisions` の lint を書き換えても通る   | コメントを除いてから照合する。2 つの lint もハッシュの照合に含める                                                                                                           |
| 改行が CRLF だと、触っていない `.kit/` が「直された」と判定される                               | `skill-tools` と同じく LF にそろえてからハッシュを取る。ファイルは UTF-8 と明示して読む                                                                                      |
| `protect_generated` の設定（`.agents/protect-generated.json`）が `.kit/` だけを守り、案内が旧名 | 検査と通知の 2 つのワークフローも `paths` に足し、キットの名前を直す                                                                                                         |

### 新しい版の通知 CI

- 検査の CI とは別のファイルにし、週 1 回と手動で動かす。`skill-tools status --source github --exit-code --json` の `templates[]` に `outdated` があれば「新しい版がある」としてジョブを失敗させる（GitHub の失敗通知で気づく）。終了コード 5 は `not-in-catalog`・`conflict`・`missing` などでも出るので、それだけで新しい版と判断せず「要対応」と分ける。5 以外の 0 でない値は「調べられなかった」とする。
- `skill-tools` の入れ方は、前例の `.github/workflows/skill-tools-live.yml`（アンブレラ）と `tools/skill-tools` の README から決める。
- 比べる相手は公開リポジトリの `main` なので、キットが `main` に入るまでは `not-in-catalog` になる。その間の表示を確かめ、README に書く。

### テストと置き場所

- `check_kits.py` は一時フォルダの空のリポジトリにキットを導入し、準備後に検査が通ることと、7 つの規約を 1 つずつ破ると、フックを入れていなくても落ちることを確かめる。落ちた理由が狙った検査であることも、出力で確かめる。`skill-tools`・`just`・`terraform` が要るので、`core/tests/` には外部のツールが要らない単体テストだけを置く。
- 導入するテストは、アンブレラの CI で既存のものとは別のジョブにする（`timeout-minutes` を付け、必須のチェックにするかを決める。[ci-policy](../../../maintenance/docs/ci-policy.md)）。このジョブは lock も Linux で作るので、macOS で作った lock が Linux で通るかは分からない。それは Step 5 の最初の push で確かめる。
- `references/` の `AGENTS.md`・`justfile`・`lefthook.yml`・`mise.toml` を、このリポジトリ自身の設定としてツールやエージェントが読まないかを確かめる。
- 検査を `check_kits.py` に寄せ、`template-create` が求める `lint_<snake>.py` は作らない（導入先で動く検査は `.kit/check.py`）。スキルの更新に含める。
- README の `## 前提と限界` には同梱するテンプレートの名前を書けない（`check_readmes.py` がエラーにする）。別の節に書く。
- `core/` に置いた時点で配布の一覧に載る。試用が終わるまでは、`description` と README に試験的であることを書く。
- 版の検査は今 `templates/**` を除外している。キットの版だけが古くなるのを防ぐため、`core/kit-*/` は対象に入れる（除外の一覧は否定を書けない glob なので、例外の持ち方も決める）。`check_versions.py` が読むのは Terraform と uv だけなので、`just`・`lefthook`・action の版は、キットの版を上げるときに手で見直すと `core/AGENTS.md` に書く。

## 実行中に判明した変更

- **検査の呼び方**: `.kit/kit.just` の `kit-check` を空にすると、`kit.just` を直接呼ぶ形でも素通りする。pre-commit と CI は、先に `.kit/check.py` を単独で呼ぶ。
- **記録から外す回避**: `--local` で `.kit/` のファイルを記録から外すと照合されなくなるので、記録にあることも検査する。
- **`backend.hcl.example`**: 導入の試行で state の置き場所の渡し方に迷ったため、例を配り、`backend.hcl` は追跡しない形に決めた。`review` の出力先の `temp/` も `.gitignore` に足した。
- **手でのコピー**: 記録（`skill-tools.templates.lock`）が無いと検査が成り立たないので、対応しない。
- **CI**: `repo-kits` ジョブを足した。provider の配布元の障害で無関係な PR が止まるため、必須にはしない。
- **確かめたこと**: 規約を破る例 23 件がすべて狙った理由で落ち、破っていない例 2 件（`.example` と CRLF）は通る。未公開の間の `kit-update` は「needs attention: … is not-in-catalog」になる。GitHub Actions ではまだ動かしていない。

## ルール更新ポイント

- `core/AGENTS.md`: キットの作り方（部品は参照する、規約には守らせる方法を添える、`check_kits.py` を実行する）
- `core/VERSIONING.md`: 規約を厳しくして、通っていたコードが落ちるようになる変更は major
- `core/README.md`: 一覧に「キット」の系統、`repo-plans`（技術が未定）との使い分け、「特定の言語・ツールに依存しない」という説明の例外
- `template-create`・`template-review`: キットの場合の基準（言語・ツールを前提にしてよい、`lint_<snake>.py` の代わりに `check_kits.py`）

## 作業単位

- [x] キット本体を作り、`check_template_versions.py`・`check_readmes.py` と手元での導入・検査を通す（`core/README.md` の一覧への登録を含む）
- [x] `check_kits.py` と単体テストを作り、7 つの規約の違反がすべて落ちることを確かめる
- [x] README だけを渡したサブエージェントに導入と小さな機能追加をさせ、詰まった所を直す
- [x] `core/AGENTS.md`・`core/VERSIONING.md`・2 つのスキルにキットの規則を足す
- [x] アンブレラ: CI のジョブ、版の検査の対象、`repo-layout.md` を更新する

## 進め方

- **実行主体**: メインエージェント。導入を試すサブエージェントには、このプランと作った経緯を渡さない。
- push はユーザーの指示があるまでしない。GitHub Actions での実際の動作は、push の後（アンブレラの CI と Step 5）に確かめる。
