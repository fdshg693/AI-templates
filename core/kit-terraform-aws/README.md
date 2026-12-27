# kit-terraform-aws

小さな AWS/Terraform のリポジトリを、規約とそれを守らせる検査がそろった状態で始めるためのキット。空のリポジトリに 1 回で入れる。

**試験的。** 実際のリポジトリでの試用が終わっていない。規約や構成が変わることがある。

- **対象**: Terraform の構成をルートに 1 つ持つリポジトリ。AGENTS.md / CLAUDE.md を読むエージェントと作業することを前提にする。
- **始め方**: [guides/install.md](guides/install.md)。入れた後の書き換えは [guides/adapting.md](guides/adapting.md)。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 入るもの

`references/` が、導入先のルートに置くものの一式。

| 層             | ファイル                                                                                                   | 更新で置き換わるか                                                       |
| -------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 規約と検査     | [`.kit/`](references/.kit/rules.md)、`.github/workflows/kit-check.yml`・`kit-update.yml`                   | はい。導入先では直さない                                                 |
| 入口           | `AGENTS.md`・`CLAUDE.md`・`README.md`                                                                      | いいえ。導入先が書き換える                                               |
| 道具立て       | `justfile`・`lefthook.yml`・`mise.toml`・`.gitignore`・`.prettierignore`・`main.tf`・`backend.hcl.example` | いいえ。`justfile` と `lefthook.yml` は `.kit/` を読み込むだけの薄いもの |
| 運用           | `plans/`（実装プラン）・`decisions/`（設計判断）。それぞれのテンプレートを一緒に導入する                   | それぞれの版で更新する                                                   |
| エージェント用 | `review` スキル、`protect_generated` フックと、その設定の `.agents/protect-generated.json`                 | スキルとフックは端末ごとに入る。設定は導入先が持つ                       |

守らせる規約は [`.kit/rules.md`](references/.kit/rules.md) にある。検査は `just check` で、pre-commit と CI も同じものを行う。AWS の認証は要らない。

## 自動で動くもの

| もの                                         | 動くとき                           | すること                                                                                 | 入れない・止める方法                                                           |
| -------------------------------------------- | ---------------------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| pre-commit（lefthook）                       | コミットのたび                     | 検査。違反があるとコミットを止める                                                       | `just setup` を実行しない（CI では止まる）                                     |
| `kit-check`（GitHub Actions）                | push・PR のたび                    | 同じ検査                                                                                 | 止めない前提                                                                   |
| `kit-update`（GitHub Actions）               | 週 1 回と手動                      | キットと同梱のテンプレートに新しい版があると、ジョブを失敗させて知らせる                 | GitHub の画面でワークフローを無効にする                                        |
| `protect_generated`（Claude Code の フック） | エージェントがファイルを編集する前 | `.kit/` とキットの CI の編集を断る。`.claude/settings.json` の `PreToolUse` に登録される | `skill-tools templates install` に `--no-deps` を付ける（`review` も入らない） |

スキルとフックは補助で、無くても検査は変わらない。

## 前提と限界

- macOS か Linux で使う。provider の lock は `darwin_arm64` と `linux_amd64` の分だけを作る。
- 必要な道具は [mise](https://mise.jdx.dev/) が入れる（`just`・`lefthook`・`terraform`・`uv`）。検査には provider を取得するためのネットワークが要る。
- 構成はルートに 1 つだけ。環境ごとにフォルダを分けて複数の構成を持つリポジトリは対象外。ルートから参照していない子モジュールは検査されない。
- 秘密はファイル名でしか見ない。`.tf` に直接書いた鍵は見つけられない。
- AWS の権限が要る検査（`plan` など）は行わない。
- 意図的な回避は止められない。lock のハッシュを書き換える、`.kit/check.py` と lock を一緒に直す、CI のファイルを消すといったもの。CI のファイルを消しただけなら、pre-commit があれば止まる。
- 新しい版は、公開されている AI リポジトリの `main` と比べる。導入したテンプレートがまだ `main` に無い間は、`kit-update` が「needs attention: … is not-in-catalog」で失敗する。

## 編集するとき

[AGENTS.md](AGENTS.md) に従う。
