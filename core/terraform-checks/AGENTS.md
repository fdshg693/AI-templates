## `terraform-checks` の作業規約

Terraform のリポジトリやフォルダに足す検査の部品。新規用の [kit-terraform-aws](../kit-terraform-aws/AGENTS.md) も `[[includes]]` でこれを参照するので、検査の正本はここだけに置く。共通の決まりは [core/AGENTS.md](../AGENTS.md#キット)、人間向けの概要は [README.md](README.md)。

**`references/` の中身は導入先の `.kit/` に置く成果物で、このフォルダで作業するときの設定ではない。**

### 場面別の参照先

| 場面                     | 読む・直す場所                                                                                                                 |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| 規約を足す・変える       | [references/rules.md](references/rules.md)、[references/check.py](references/check.py)、`core/check_kits.py` の `SCENARIOS`    |
| 既存のフォルダに合わせる | [guides/adopt.md](guides/adopt.md)                                                                                             |
| pre-commit と CI の例    | [guides/adopt.md](guides/adopt.md#つなぎの例)。`core/check_kits.py` がここから読んで実行する                                   |
| 道具の版を上げる         | `guides/adopt.md` の例の `mise.toml` と action、`references/` と例の `--python`。`kit-terraform-aws` の `mise.toml` とそろえる |

### 編集時のルール

- 配るファイルはすべて上流が持つ。足したら `check.py` の `PROTECTED` にも足す。
- 検査を外す設定は作らない。合わない規約があるフォルダには、この部品を入れない。
- 構成の場所などを設定に書かせず、追跡しているファイルから見つける。書き漏れた分が検査されないまま通るため。
- ファイルの中身を読む道具には、追跡しているファイルだけを渡す。無視されているファイルには本物の値があり、出力に漏れるため。
- `kit.just` に `set` を書かない。導入先の `justfile` の同じ設定と重複するとエラーになるため。繰り返しや条件は `check.py` に置く。
- 規約は、`kit-gaps` が違反と直し方を出せる形で `check.py` に足す。
- 変えたら、テンプレート集のルートで `uv run core/check_kits.py` と `uv run python -m unittest discover -s core/tests` を実行する。
