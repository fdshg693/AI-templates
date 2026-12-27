# {project-name}

{このリポジトリが作るものと、使う人を 1〜2 文で書く}

## 作業の決まり

- 作業の前に `.kit/rules.md` を読む。守る規約と、検査が落ちたときの直し方がある。
- 機能を足す前に、`plans/AGENTS.md` に従ってプランを書く。
- 設計判断を書く・変えるとき、判断に関わるコードを変えるときは、`decisions/AGENTS.md` に従う。
- `terraform apply` と `terraform destroy` の前に、`terraform plan` の結果を人に見せて確認を取る。
- 終わる前に `just check` を通す。

## このリポジトリだけの決まり

（コミットの件名とブランチ、タグ、命名など。無ければこの節を消す）
