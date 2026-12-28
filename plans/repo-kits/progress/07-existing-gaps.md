# 既存のフォルダに入れたときの差分と、切り出しの試行

2026-12-28。`infra` とアンブレラの使い捨ての clone で試した。元のリポジトリは変えていない。skill-tools 0.36.1、Terraform 1.17.3、lefthook 2.3.3。

## 今のキットを `skill-tools-telemetry/` に入れた結果

`skill-tools templates install kit-terraform-aws --no-deps` をフォルダの中で実行した。

| 見たもの         | 結果                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 既存のファイル   | `.gitignore`・`README.md`・`justfile` は残る                                                                                                     |
| 余計に入るもの   | `main.tf`（ダミー）、`backend.hcl.example`、`lefthook.yml`、`.github/workflows/`、`plans/`、`decisions/`。`infra` には既に `infra/plans/` がある |
| `check.py`       | 14 件。`.gitignore` の行が 11、lock が 1、`justfile` が 2                                                                                        |
| `kit-validate`   | ダミーの `main.tf` に lock が無く落ちる。`terraform/` の本物は見ない。lock を作れば、本物を見ないまま通る作り                                    |
| 本物の構成       | `fmt -check` は通る。`terraform/` で `init -backend=false -lockfile=readonly` と `validate` も通る                                               |
| provider の lock | macOS（arm64）・Linux・Windows の 3 つに対応済み。作り直しても差分なし                                                                           |

`.gitignore` の 11 件のうち、親の `infra/.gitignore` も含めて実際に追跡されうるもの:

- フォルダの直下: `*.tfstate`、`*.tfstate.*`、`*.tfvars`、`*.tfvars.json`、`tfplan`、`*.tfplan`、`.env.*`、`*.key`、`.terraform/`
- `terraform/` の中: `*.tfvars.json`、`tfplan`、`.env.*`、`*.key`

`.env` と `*.pem` は親の `.gitignore` で足りている。行の有無で判定すると、この 2 行まで足させることになる。

## `infra` の 5 フォルダ

| フォルダ                | クラウド | 構成の場所          | `fmt` |
| ----------------------- | -------- | ------------------- | ----- |
| `skill-tools-telemetry` | AWS      | `terraform/`        | 通る  |
| `agent-mailbox`         | AWS      | `terraform/`        | 通る  |
| `ai-logs`               | AWS      | `terraform/ingest/` | 通る  |
| `agent-log-archive`     | Azure    | `terraform/`        | 通る  |
| `azure-speech`          | Azure    | `terraform/`        | 通る  |

`fmt` は、無視された `*.tfvars` の無い clone での結果。手元の `ai-logs` は、無視されている `terraform/ingest/terraform.tfvars` の整形で落ちる。今の検査が追跡外のファイルも読むため（レビューで確認）。

## 部品への切り出し

| 試したこと                                                    | 結果                                                              |
| ------------------------------------------------------------- | ----------------------------------------------------------------- |
| `includes` の `to = "."`                                      | 使えない（`includes.to is not a safe relative path`）             |
| `.kit/` の中身を部品にし、キットから `to = ".kit"` で参照する | 入る。記録は部品とキットに分かれる                                |
| 部品だけを `skill-tools-telemetry/` に入れる                  | `.kit/` の 5 ファイルと `skill-tools.templates.lock` だけが増える |

部品にした `check.py` の動作は未確認（照合先が `kit-terraform-aws` の記録のままなので、直さないと落ちる）。

## `infra` の pre-commit とのつなぎ

- `root: sub/` と `glob: "**/*"` を付けたジョブは、`sub/` の中で動き、`sub/` に変更が無いコミットでは飛ばされる。
- 共有の設定を `extends` で読み、自分のジョブを足すと、自分のジョブが先に動いた。共有側に `piped: true` があるので、先のジョブが落ちると共有のジョブは動かない。
- アンブレラの整形（ruff・Prettier）を `.kit/` に掛けても、今の中身は変わらない。変わると、配布元との照合で落ちる。
- `skill-tools-telemetry` の `just test` は約 2 秒。

## レビューで見つかったこと

サブエージェントが使い捨ての場所で動かして確かめた。Windows と GitHub Actions では動かしていない。

- `fmt -check -diff -recursive` は、整形の崩れた無視済みの `terraform.tfvars` の値を表示する。
- linked worktree の pre-commit では、`GIT_DIR` のためにサブフォルダが作業ツリーのルートとみなされる。`GIT_DIR` だけを外すと直る。
- Git のルートの `lefthook.yml` だけを変えたコミットでは、`root:` 付きのジョブが飛ばされる。
- `kit.just` に `set windows-shell` を足すと、導入先の同じ設定と重複してエラーになる。
- `[tools]` だけの `mise.toml` は、信頼していなくても動く（mise 2026.12.3）。止まるのは、指定した版の道具が入っていないとき。
