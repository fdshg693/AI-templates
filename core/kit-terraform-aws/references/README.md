# {project-name}

{このリポジトリが作るものを 1〜2 文で書く}

## 準備

[mise](https://mise.jdx.dev/) を入れてから、clone した後に 1 回実行する。

```bash
mise trust && mise install
just setup
```

`just` などが `command not found` になるときは、[mise をシェルで有効にする](https://mise.jdx.dev/getting-started.html)。有効でないと、コミットも pre-commit で止まる。

エージェント用のスキルとフックも使うなら、`skill-tools templates install kit-terraform-aws` を実行する（無くても作業できる）。

## 検査

```bash
just check
```

pre-commit と CI も同じ検査を行う。規約は `.kit/rules.md` にある。AWS の認証は要らない。

## AWS に反映する

state を置く S3 バケットを先に用意する。初回は `backend.hcl.example` を `backend.hcl` にコピーし、バケット名を書き換える。

```bash
terraform init -backend-config=backend.hcl
terraform plan
terraform apply
```
