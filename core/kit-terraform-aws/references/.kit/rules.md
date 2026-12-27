# 規約

キットが持つファイル。このリポジトリで直接直さない。このリポジトリだけの規約はルートの `AGENTS.md` に書く。

## 検査で守らせる規約

`just check` で確かめる。同じ検査を pre-commit と CI も行い、違反があるとコミットと CI が止まる。検査を外したり弱めたりして通さず、違反の方を直す。

| 規約                                                                                             | 直し方                                                                                                                                |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| 秘密を含みうるファイル（state・保存した plan・`*.tfvars`・`.env`・`*.pem`・`*.key`）を追跡しない | `git rm --cached <path>`。値の例は `terraform.tfvars.example` のように `.example` を付けて書く。push した後なら、その秘密を取り替える |
| `.gitignore` に必須の行を残す                                                                    | 表示された行を足す                                                                                                                    |
| Terraform の整形を通す                                                                           | `terraform fmt -recursive`                                                                                                            |
| 構文と参照が正しく、provider の lock をコミットする                                              | provider を足したり版を変えたりしたら `just setup` を実行し、`.terraform.lock.hcl` をコミットする                                     |
| `.kit/` とキットの CI（`.github/workflows/kit-*.yml`）を直さない                                 | 表示されたコマンドで元に戻す。足したい検査は `justfile` の `check-local` に、CI は別のファイルに書く                                  |
| `justfile` と `lefthook.yml` からキットの読み込みを外さない                                      | 表示された行を戻す                                                                                                                    |
| プランと設計判断の書式を守る                                                                     | `plans/AGENTS.md`・`decisions/AGENTS.md` を読んで直す                                                                                 |

Terraform の構成はルートに 1 つだけ置く。分けたいときは子モジュールにし、ルートから参照する。参照していないモジュールは検査されない。`*.example` の中身も検査されないので、変数を変えたら手で合わせる。

## 文章だけの規約

検査では気づけないので、自分で守る。

- 機能を足す前に `plans/` にプランを書く。書き方は `plans/AGENTS.md`。
- `terraform apply` と `terraform destroy` の前に、`terraform plan` の結果を人に見せて確認を取る。課金やデータの消失は取り消せないため。
- 設計判断は `decisions/` に残す。残す対象は `decisions/guides/decision-writing.md` の「書く対象」で決める。
