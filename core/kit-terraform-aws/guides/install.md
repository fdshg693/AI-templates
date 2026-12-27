# 導入する

読む場面: 新しいリポジトリを始めるとき。終わると、検査が通り、最初のコミットができている。

## 要るもの

- [git](https://git-scm.com/)、[mise](https://mise.jdx.dev/)
- [skill-tools](https://github.com/fdshg693/AI-tools/tree/main/skill-tools)（0.30.0 以降）

## 手順

空のリポジトリ（無ければ `git init`）のルートで行う。

1. キットを入れる。

   ```bash
   skill-tools templates install kit-terraform-aws --dry-run   # 何が置かれるかを見る
   skill-tools templates install kit-terraform-aws
   ```

   `review` スキルと `protect_generated` フックも `.claude/` に入り、フックは以後自動で動く（[何をするか](../README.md#自動で動くもの)）。入れないなら `--no-deps` を付ける。Claude Code 以外で使うなら `--agent codex` のように指定する。その場合は、フックの登録先（`.codex/` など）も `.gitignore` に足す。

2. 道具を入れ、provider の lock と pre-commit を用意する。

   ```bash
   mise trust && mise install
   mise exec -- just setup
   ```

   `just setup` は provider を 3 つの OS 向けに取得するので、数分かかることがある。mise をシェルで有効にしていれば、以後の `mise exec --` は要らない。有効にしていないシェルやエディタからのコミットは、pre-commit が `command not found` で止める。そのときは [mise を有効にする](https://mise.jdx.dev/getting-started.html)か、`mise exec -- git commit` を使う。

3. ステージしてから検査する。検査は Git が追跡しているファイルを見るので、先にステージしないと落ちる。

   ```bash
   git add -A
   mise exec -- just check
   ```

   最後まで進み、終了コードが 0 なら導入できている。

4. コミットする。`.terraform.lock.hcl` と `skill-tools.templates.lock` も入れる。

5. [導入後に書き換える](adapting.md)へ進む。

## 既にファイルがあるリポジトリに入れるとき

`README.md`・`.gitignore`・`justfile` などが既にあれば、そのまま残る。`just check` が足りない行を 1 つずつ示すので、手で足す。置かれるはずだった中身は、テンプレート集の `core/kit-terraform-aws/references/` にある。

Terraform の構成が既にあるなら、このキットでなく検査の部品だけを入れる（[terraform-checks の手順](../../terraform-checks/guides/adopt.md)）。キットはダミーの `main.tf` や `plans/` も置くため。

## clone した後

スキルとフック、pre-commit は端末ごとに入れる。

```bash
mise trust && mise install
mise exec -- just setup
skill-tools templates install kit-terraform-aws   # スキルとフックを使うときだけ
```

## 手でコピーする

skill-tools を使わない導入には対応しない。キットのファイルが書き換えられていないかを、`skill-tools templates install` が書く `skill-tools.templates.lock` と比べて検査するため。
