# 既存のフォルダを合わせる

読む場面: 既にある Terraform のリポジトリか、その中の 1 フォルダに検査を入れるとき。終わると、`.tf` を変えずに検査が通り、pre-commit と CI で守られる。

以下の「対象のフォルダ」は、検査を入れるフォルダを指す。リポジトリのルートでも、その中のフォルダでもよい。本番のリソースがある前提で進め、`terraform apply` は行わない。

## 要るもの

- `git`、`terraform`、[just](https://just.systems/)、[uv](https://docs.astral.sh/uv/)、[lefthook](https://lefthook.dev/)
- [skill-tools](https://github.com/fdshg693/AI-tools/tree/main/skill-tools)（0.30.0 以降）

## 手順

`git status` がきれいな状態から始める。コマンドは、断りが無ければ対象のフォルダで実行する。

1. 部品を入れる。`.kit/` と `skill-tools.templates.lock` だけが増える。

   ```bash
   skill-tools templates install terraform-checks --dry-run
   skill-tools templates install terraform-checks
   ```

   端末ごとの作業状態 `.skill-tools/` もできる。`.gitignore` で無視されていなければ足す。

2. 差分を見る。`[gap]` が今との差分で、下に直し方が出る。

   ```bash
   just --justfile .kit/kit.just --working-directory . kit-gaps
   ```

   検査は Git が追跡しているファイルだけを見る。新しく作った `.tf` や lock は、`git add` してから見る。

3. 差分を 1 つずつ、[下の表](#差分の扱いを決める)で振り分けて合わせる。
4. [つなぎの例](#つなぎの例)を写して、pre-commit と CI から呼ぶ。[エージェントの指示と整形の除外](#一緒に直すもの)も済ませる。
5. `git add` してから、もう一度確かめる。

   ```bash
   just kit-gaps    # すべて [ok] になる
   just check       # 終了コードが 0 になる
   git diff --cached --stat -- '*.tf'   # 何も出ない（整形で直した場合を除く）
   ```

6. まとめて 1 つのコミットにする。つなぎの有無も検査するので、分けると途中のコミットで落ちる。`lefthook install` をまだしていなければ、先にリポジトリのルートで行う。

## 差分の扱いを決める

迷ったら上を選ぶ。

| 扱い             | 選ぶとき                                                                                                                         |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| 導入先を合わせる | 既定。下の表のとおりに直す                                                                                                       |
| 部品を直す       | 導入先の形にも理由があり、ほかの既存リポジトリでも起きる。`.kit/` を直接直さず、テンプレート集の `core/terraform-checks/` を直す |
| 入れない         | 規約そのものが合わない。例外の設定は無いので、`skill-tools templates remove terraform-checks` で外す                             |

| `[gap]` の行                                  | 合わせ方                                                                                                                                                                                                        |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `files that may hold secrets are not tracked` | 中身を見てから `git rm --cached` する。push 済みの秘密は取り替える                                                                                                                                              |
| `git ignores files that may hold secrets`     | 表示された行を、対象のフォルダの `.gitignore` に足す（無ければ作る）。`.env.example` などの例を追跡しているなら、その下に `!*.example` も足す                                                                   |
| `provider locks are tracked`                  | `just --justfile .kit/kit.just --working-directory . kit-lock` を実行し、`git add` する。既にある lock は、記録済みの版を変えずに OS の分を足す。使っていないモジュールなら消す                                 |
| `files of the template are unchanged`         | 表示されたコマンドで戻す                                                                                                                                                                                        |
| `justfile, pre-commit and CI run the checks`  | [つなぎの例](#つなぎの例)を写す                                                                                                                                                                                 |
| `terraform fmt`                               | `terraform fmt <path>` で直す。`.tf` が変わるので、`terraform plan` に差分が出ないことを確かめてから取り込む                                                                                                    |
| `terraform validate`                          | 表示されたエラーを直す。lock が原因なら（別の OS だけで作った lock など。`checksums` のエラーになる）、上の行の `kit-lock` で先に合わせる。`.tf` の書き換えが要るなら、この作業に含めず、先に別の変更として直す |

構成のフォルダは動かさない。どこにあっても検査が見つける。

## つなぎの例

`{folder}` は、リポジトリのルートから対象のフォルダへのパス（`services/api` など）に置き換える。既にファイルがあれば、足りない部分だけを足す。

### justfile

対象のフォルダに置く。既にある `justfile` なら、`import` の行と 2 つのレシピを足す。`set` やほかのレシピはそのまま残せる。

```just
import '.kit/kit.just'

# 手元の検査。pre-commit と CI は kit-check と check-local を直接呼ぶ
check: kit-check check-local

# このフォルダだけの検査を足す（テストなど。無ければ空のまま）
check-local:
```

`check-local` に認証が要るものを入れない。CI でも動くため。

### 道具の版

対象のフォルダの `mise.toml` に書く。CI がここから入れる。版は、手元で使っているものに合わせる。リポジトリに既に `mise.toml` があり、同じ道具の版が決まっていれば、その版にそろえる。

`lefthook` の行は、リポジトリのルートに入れたときだけ書く。pre-commit はルートで動き、フォルダの `mise.toml` を見ないため。

別の方法で道具を入れているなら要らないが、下の CI の例の `mise-action` も自分の方法に置き換える。

```toml
[tools]
just = "1.59.0"
lefthook = "2.3.3"
terraform = "1.17.3"
uv = "0.13.15"
```

### リポジトリのルートに入れたとき

```yaml
# lefthook.yml
extends:
  - .kit/lefthook.yml
```

```yaml
# .github/workflows/terraform-checks.yml
name: terraform-checks

on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v6
      - uses: jdx/mise-action@v5
      # kit.just 自体が書き換えられたときに気づくため、先に単独で呼ぶ
      - run: uv run --no-project --python 3.13 .kit/check.py
      - run: just --justfile .kit/kit.just --working-directory . kit-check
      - run: just check-local
```

### リポジトリの中のフォルダに入れたとき

どちらのファイルも、対象のフォルダでなくリポジトリのルートに置く。フォルダの中に置いても動かない。

```yaml
# lefthook.yml
pre-commit:
  jobs:
    - name: "{folder}: kit files"
      root: "{folder}/"
      glob: "**/*"
      run: uv run --no-project --python 3.13 .kit/check.py
    - name: "{folder}: kit check"
      root: "{folder}/"
      glob: "**/*"
      run: just --justfile .kit/kit.just --working-directory . kit-check
    - name: "{folder}: local check"
      root: "{folder}/"
      glob: "**/*"
      run: just check-local
```

既に `pre-commit` があれば、`jobs` にこの 3 つを足す。`extends` で読み込んだ設定とも一緒に動く。

このフォルダに変更が無いコミットでは動かない。ルートの `lefthook.yml` やワークフローだけを変えて、つなぎを外したときも止まらないので、CI で気づく。

```yaml
# .github/workflows/terraform-checks.yml
name: terraform-checks

# paths で絞らない。ルートの lefthook.yml や .gitignore だけの変更でも、つなぎが外れていないかを見るため。
on:
  push:
  pull_request:

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    defaults:
      run:
        working-directory: "{folder}"
    steps:
      - uses: actions/checkout@v6
      # working-directory は uses に効かない
      - uses: jdx/mise-action@v5
        with:
          working_directory: "{folder}"
      # kit.just 自体が書き換えられたときに気づくため、先に単独で呼ぶ
      - run: uv run --no-project --python 3.13 .kit/check.py
      - run: just --justfile .kit/kit.just --working-directory . kit-check
      - run: just check-local
```

2 つ目のフォルダに入れるときは、pre-commit のジョブを足し、ワークフローはフォルダごとに別のファイルにする。

## 一緒に直すもの

- 対象のフォルダの `AGENTS.md`（無ければリポジトリのルートのもの）に、次の 2 つを書く。`.kit/` を直接直さないこと。終わる前に、対象のフォルダで `just check` を通すこと（規約と直し方は `.kit/rules.md`）。
- 整形ツールを使うリポジトリでは、`.kit/` を対象から外す（[共通の手順](../../README.md#整形ツールの対象から外す)）。整形で変わると、検査が落ちる。親のリポジトリの整形がこのリポジトリも対象にするなら、親の側で外す。

## 合わせた後

- clone した人は、道具を入れて `lefthook install` を 1 回実行する。
- provider を足したり版を変えたりしたら、`just kit-lock` を実行して lock をコミットする。

### 新しい版を取り込む

```bash
skill-tools status                                        # 新しい版が出ているか
skill-tools templates update terraform-checks --dry-run
skill-tools templates update terraform-checks             # 規約が厳しくなる版は、作業を読んでから --major を付ける
just kit-gaps
```

CI で知らせるなら、次を置く。新しい版があると、ジョブを失敗させる。リポジトリのルートに入れたときは、`defaults` を消し、`mise-action` の `working_directory` の行も消す。

```yaml
# .github/workflows/terraform-checks-update.yml
name: terraform-checks-update

on:
  schedule:
    - cron: "17 0 * * 1"
  workflow_dispatch:

permissions:
  contents: read

jobs:
  update:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    defaults:
      run:
        working-directory: "{folder}"
    steps:
      - uses: actions/checkout@v6
      - uses: jdx/mise-action@v5
        with:
          install_args: uv
          working_directory: "{folder}"
      - run: uv tool install --python 3.13 "git+https://github.com/fdshg693/AI-tools.git@main#subdirectory=skill-tools"
      - run: uv run --no-project --python 3.13 .kit/check_update.py
        env:
          GITHUB_TOKEN: ${{ github.token }}
```

公開されている AI リポジトリの `main` と比べるので、入れた版がまだ `main` に無い間は `not-in-catalog` で失敗する。
