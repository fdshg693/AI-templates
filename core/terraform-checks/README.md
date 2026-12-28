# terraform-checks

既にある Terraform のリポジトリか、その中の 1 フォルダに、規約の検査を足す部品。今との差分を一覧で見て、1 つずつ合わせられる。

**試験的。** 実際のリポジトリでの試用が終わっていない。規約や構成が変わることがある。

- **対象**: Terraform の構成が 1 つ以上あり、Git で管理しているフォルダ。構成はどこにあっても、いくつあってもよい。クラウドは問わない。
- **始め方**: [guides/adopt.md](guides/adopt.md)

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 入るもの

`.kit/` の 5 ファイルと、導入の記録 `skill-tools.templates.lock` だけ。既存のファイルは変えない。`.kit/` は更新で置き換わるので、導入先では直さない。

守らせる規約は [rules.md](references/rules.md) にある。`.kit/` を読み込む行と、pre-commit・CI からの呼び出しは、導入先が自分のファイルに足す（[例](guides/adopt.md#つなぎの例)）。足りなければ検査が知らせる。

| コマンド        | すること                                                             |
| --------------- | -------------------------------------------------------------------- |
| `just check`    | すべての検査。最初に落ちた種類で止まる                               |
| `just kit-gaps` | 規約ごとに、合っているか、違うなら直し方を出す。途中で止まらない     |
| `just kit-lock` | すべての構成の provider の lock を、macOS・Linux・Windows 向けに作る |

自動で動くのは、導入先がつないだ pre-commit と CI だけ。AWS などの認証は要らず、`plan` や `apply` は行わない。

## 前提と限界

- `git`・`just`・`terraform`・`uv` と、pre-commit に [lefthook](https://lefthook.dev/) を使う。CI の例は GitHub Actions。導入には [skill-tools](https://github.com/fdshg693/AI-tools/tree/main/skill-tools) が要る。
- Windows では試していない。`just` のレシピには `sh`（Git for Windows に入っている）が要る。
- `.tf` を書き換えたり、構成を動かしたりはしない。規約が合わないフォルダには入れない。検査を部分的に外す設定は無い。
- provider の取得にネットワークが要る。検査用の provider を構成ごとの `.terraform/kit-check/` に置くので、普段の `.terraform/` とは別にディスクを使う。`TF_PLUGIN_CACHE_DIR` を設定すると共有できる。
- 秘密はファイル名でしか見ない。`.tf` に直接書いた鍵は見つけられない。
- つなぎの有無は文字列で見る。わざと動かない形にしたものは見つけられない。
- サブフォルダの pre-commit は、そのフォルダの変更だけで動く。リポジトリのルートの `lefthook.yml` やワークフローだけを変えたコミットでは動かないので、CI で気づく。
- `.kit/` と記録を一緒に書き換えるような、意図的な回避は止められない。

## 編集するとき

[AGENTS.md](AGENTS.md) に従う。
