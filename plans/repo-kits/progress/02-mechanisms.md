# Step 2 の詳細: 配り方の比較と試行（2026-12-27）

要約と判断は [02-research-mechanisms.md](../02-research-mechanisms.md)。

## 試行の条件

- アンブレラをサブモジュールごと使い捨てで clone し、その `core/` に試作 `kit-terraform-mvp` を置いた。`skill-tools` 0.36.1、Terraform 1.17.3、macOS（arm64）。
- 試作の構成: 上流が持つ `.kit/`（`kit.just`・`lefthook.yml`・`check.py`・`rules.md`）と CI のワークフロー、導入先が持つ（`seed`）薄い `justfile`・`lefthook.yml`・`.gitignore`・`mise.toml`・`main.tf`・`AGENTS.md` など。`plans` と `decisions` を `[[includes]]`、`review` と `protect_generated` を `[bundle]` にした。
- GitHub Actions は実行していない。ワークフローは actionlint と、中のコマンドの手元での実行だけ。

## 導入と検査

| 試したこと                            | 結果                                                                                                                           |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 空のリポジトリに導入 → 準備 → 検査    | 通る。AWS の認証は要らない。provider の取得にネットワークが要る                                                                |
| 準備の前に検査                        | `.terraform.lock.hcl` が無く落ちる（`-lockfile=readonly`）                                                                     |
| 既に `README.md`・`.gitignore` がある | どちらも残り、手で取り込むよう案内される。足りない除外の行は `check.py` が 4 件とも指摘                                        |
| `--no-deps`                           | テンプレートは全部入り、スキルとフックは名前だけ案内                                                                           |
| `--agent codex`                       | フックは `.codex/` に登録される。Codex での信頼の操作が別に要る。スキルは `.claude/skills` に入る                              |
| clone 直後                            | `templates install <キット>` の再実行 1 回で、スキルとフックがそろう。`skills sync`＋`hooks sync` でもそろうが、一覧を別に持つ |
| 非公開の規約                          | 導入先の `check-local` から環境変数のパスで呼べる。無い環境では「SKIPPED」と出して通る                                         |
| `protect_generated` フック            | `.kit/` の編集を拒否し、`main.tf` は通す                                                                                       |
| `prettier --check .`                  | `.kit/`・`plans/`・`decisions/` の除外は効く。同梱の JSON 1 件だけ書式の指摘                                                   |

## 規約を破ったとき（フックもスキルも無い clone）

| 違反                                                                             | `just check` | `.kit/kit.just` を直接呼ぶ |
| -------------------------------------------------------------------------------- | ------------ | -------------------------- |
| state の追跡、整形崩れ、無効な参照、`.kit/` の編集、除外の行の削除、プランの書式 | すべて落ちる | 未実施（同じレシピ）       |
| 導入先の `justfile` で `check` を空にする                                        | **通る**     | 落ちる                     |
| `allow-duplicate-recipes` でキットのレシピを上書きし、state を追跡する           | **通る**     | 落ちる                     |

pre-commit を直接呼ぶ形に直した後、`check` を空にしたコミットが止まることも確かめた。

## 更新

導入先が `justfile`・`lefthook.yml`・`.gitignore` に書き足した状態で更新した。

| 上流の変更                                  | 結果                                                                           |
| ------------------------------------------- | ------------------------------------------------------------------------------ |
| 1.1.0: 規約の説明と、`seed` の `.gitignore` | 説明は届く。`.gitignore` は届かず、変わったことだけ知らされる                  |
| 2.0.0: `check.py` に規約を 1 つ追加         | 既定では見送られ、導入先の作業だけ表示。`--major` で入り、導入先の検査が落ちた |
| 両方を通して                                | 衝突 0 件。導入先の書き足しは残り、足したレシピも動いた                        |

## 新しい版に気づく

- `status --exit-code` は、古いと 5、最新で部品だけ欠けていると 0。`--offline` では古いことが分からない。
- `--source github` でも動き、約 4 秒。比べる相手は公開リポジトリの `main` で、そこの `plans` は 2.1.0（手元は 2.3.0）。手元の未公開の版を source にすると古い、GitHub を source にすると最新、と結果が分かれる。

## 設定の分割

| 設定                      | 分けられるか | 補足                                                                                                     |
| ------------------------- | ------------ | -------------------------------------------------------------------------------------------------------- |
| `justfile`                | はい         | `import`。同名のレシピは既定でエラー、`allow-duplicate-recipes` で導入先が勝つ                           |
| `lefthook.yml`            | はい         | `extends`。共有側が後から適用されるので、導入先の `lefthook.yml` では上書きできない（公式文書）          |
| `mise.toml`               | はい         | `.mise/conf.d/*.toml` が読まれ、ルートの `mise.toml` が勝つ。立案時の見込みと違う                        |
| ruff                      | はい         | `extend` に共有の `ruff.toml` を書く。導入先で規則を足せた                                               |
| CI                        | はい         | ファイルを分ける。reusable workflow でも配れるが、公開リポジトリから呼べるのは公開のものだけ（公式文書） |
| `.gitignore`              | いいえ       | 下のフォルダの `.gitignore` は上に効かない。必要な行があるかを検査する                                   |
| `pyproject.toml` の他の節 | 未確認       | Terraform では使わない                                                                                   |

## 外部の道具と例

Web で確かめた内容。実際に動かしてはいない。

| 軸                   | Copier 9.19.2                                                                                          | cruft 2.17.0                                                                     | GitHub のテンプレート                                                                                                                                                                                                                            |
| -------------------- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 値の埋め込み         | あり（回答を保存）                                                                                     | あり                                                                             | 公式の頁に記載なし                                                                                                                                                                                                                               |
| 更新                 | [差分の再適用と 3-way](https://copier.readthedocs.io/en/stable/updating/)。衝突はマーカーか `.rej`     | [パッチと 3-way](https://cruft.github.io/cruft/)                                 | [履歴を引き継がない](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)。[非公式の Action](https://github.com/AndreasAugustin/actions-template-sync) は既定でテンプレート側が勝つ |
| 新しい版の検知       | `copier check-update`                                                                                  | `cruft check`                                                                    | 無し                                                                                                                                                                                                                                             |
| スキル・フックの導入 | `_tasks`（[`--trust` が要る](https://copier.readthedocs.io/en/stable/configuring/)）などで自分でつなぐ | hooks で自分でつなぐ                                                             | 別の仕組みが要る                                                                                                                                                                                                                                 |
| 気になる点           | 作業ツリーが clean でないと更新できない                                                                | [前の版から約 2 年空いて再開したばかり](https://github.com/cruft/cruft/releases) | —                                                                                                                                                                                                                                                |

- 公開例（どれも小規模か個人）: [agent-harness](https://github.com/Marius-Juston/agent-harness)、[agentic-harness](https://github.com/joe-yama/agentic-harness)、[repo-law](https://github.com/zuwarskej/repo-law) は Copier で配り、CI で検査する。agent-harness は `CLAUDE.md` を導入先のものにして、上流が持つ規約の文書を読み込む。試作と同じ分け方。
- 行単位のマージの失敗例: agent-harness では、Copier の更新で `settings.json` の `hooks` キーが二重になり、片方が黙って無効になった（[issue 816](https://github.com/Marius-Juston/agent-harness/issues/816)）。
- 設定の公式文書: [just](https://just.systems/man/en/imports.html)、[lefthook](https://lefthook.dev/configuration/extends/)、[mise](https://mise.jdx.dev/configuration.html)、[GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations)

## 確かめていないこと

- Linux で `-lockfile=readonly` が通るか（Docker が動いていなかった。lock には linux_amd64 のハッシュを入れてある）
- 実際の GitHub Actions、CI への `skill-tools` の導入
- 新しいセッションのエージェントが規約に沿うか（Step 4・5 で見る）
