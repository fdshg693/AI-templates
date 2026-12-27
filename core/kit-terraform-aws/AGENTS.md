## `kit-terraform-aws` の作業規約

1 種類のリポジトリに要るものを 1 回で入れるキット。キットに共通する決まりは [core/AGENTS.md](../AGENTS.md#キット)、人間向けの概要は [README.md](README.md)。

**`references/` の中の `AGENTS.md`・`justfile`・`lefthook.yml`・`mise.toml` などは導入先に配る成果物で、このフォルダで作業するときの設定ではない。**

### 場面別の参照先

| 場面                         | 読む・直す場所                                                                                       |
| ---------------------------- | ---------------------------------------------------------------------------------------------------- |
| 規約や検査を足す・変える     | 部品の [terraform-checks](../terraform-checks/AGENTS.md)。検査の正本はそちらに置く                   |
| 導入の手順を変える           | [guides/install.md](guides/install.md)、`template.toml` の `after_install`                           |
| 導入後に書き換える所を変える | [guides/adapting.md](guides/adapting.md)                                                             |
| 道具の版を上げる             | `references/mise.toml`、2 つのワークフローの action と `--python`。`terraform-checks` の版とそろえる |

### 編集時のルール

- `references/` は導入先のルートと同じ構造に保つ。
- このキットで上流が持つファイルは `.github/workflows/kit-*.yml` だけにする。足したら `terraform-checks` の `check.py` の `PROTECTED` にも足す。導入先が書き換えるものは `template.toml` の `seed` に書く。
- `seed` の変更は、導入済みのリポジトリに届かない。必ず要る行は `terraform-checks` の `check.py` で見る。
- pre-commit と CI は、導入先の `justfile` を通さずに `.kit/kit.just` を直接呼ぶ。導入先が `check` を空にすると素通りするため。
- `references/` の文書から `plans/`・`decisions/` へはリンクにせず、バッククォートのパスで書く。ここには相手が無く、リンクの検査で止まるため。
- 変えたら、テンプレート集のルートで `uv run core/check_kits.py kit-terraform-aws` と `uv run python -m unittest discover -s core/tests` を実行する。
