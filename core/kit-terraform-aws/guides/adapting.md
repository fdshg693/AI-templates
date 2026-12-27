# 導入後に書き換える・足す・更新する

読む場面: [導入](install.md)が終わった直後と、規約や検査を足したいとき、新しい版が出たとき。

## 最初に書き換えるもの

| ファイル    | 書き換える所                                                                                                                     |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `README.md` | `{project-name}` と概要                                                                                                          |
| `AGENTS.md` | `{project-name}` と概要、「このリポジトリだけの決まり」                                                                          |
| `main.tf`   | リージョン、state の置き場所。S3 を使わないなら `backend "s3" {}` を消す（消すと state は手元の `terraform.tfstate` に置かれる） |

どれも更新では上書きされない。書き換えたら `just check` を通してコミットする。

### state の置き場所

`main.tf` の `backend "s3" {}` は空のままにし、バケット名などは追跡しない `backend.hcl` で渡す。アカウントに固有の名前をリポジトリに書かずに済む。

1. state を置く S3 バケットを作る（キットは作らない）。
2. `backend.hcl.example` の `{project-name}` とリージョンを書き換えてコミットする。
3. `backend.hcl` にコピーし、バケット名を書き換えて `terraform init -backend-config=backend.hcl` を実行する。

検査は backend に接続しないので、バケットが無くても通る。`backend "s3" {}` を消したときは `backend.hcl.example` も消す。

## 検査を足す

`justfile` の `check-local` に書く。pre-commit と CI からも呼ばれる。

```just
check-local:
    terraform test
```

CI を足すときは、`kit-check.yml` を直さずに別のワークフローを作る。

### 公開できない規約を検査する

組織や個人に固有の規約は、中身をリポジトリに書かず、外にある検査を呼ぶ。検査が無い環境では飛ばし、飛ばしたことを必ず出力する。黙って通すと、検査されたと誤解するため。

次の例は、`EXAMPLE_ORG_RULES` に検査のスクリプトのパスを入れておく形。

```just
check-local:
    @if [ -n "${EXAMPLE_ORG_RULES:-}" ]; then "$EXAMPLE_ORG_RULES" .; else echo "SKIPPED: EXAMPLE_ORG_RULES is not set"; fi
```

## 規約が合わないとき

`.kit/` は直さない。直しても検査が落ち、更新でも衝突する。上流を直して版を上げるか、キットをやめる。やめるときは `skill-tools templates remove kit-terraform-aws --dry-run` で、消えるものを先に確かめる。

## 新しい版を取り込む

`kit-update` が失敗したら、ログの表示で分ける。

| 表示              | すること                                                                                             |
| ----------------- | ---------------------------------------------------------------------------------------------------- |
| `new version`     | 下の手順で取り込む                                                                                   |
| `needs attention` | `skill-tools status` で状態を見る。`not-in-catalog` は、その版がまだ公開されていないだけのことがある |
| `could not check` | 動かし直す。続くなら、ログで skill-tools の導入か GitHub への接続を見る                              |

```bash
skill-tools templates update terraform-checks --dry-run   # ログに出た名前を指定する
skill-tools templates update terraform-checks             # 規約が厳しくなる版は、作業を読んでから --major を付ける
just check
```

検査は `terraform-checks`、キットの CI は `kit-terraform-aws`、プランと設計判断は `plans` と `decisions` の名前で、別々に更新する。`mise.toml` などの書き換えるファイルには、上流の変更が届かない。道具の版は自分で上げる。
