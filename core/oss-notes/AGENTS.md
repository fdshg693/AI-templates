## `oss` の作業規約

OSS を読んで学び、貢献するときの記録を置く場所。OSS 1件につき `{project}/` を1つ作り、読んで分かったこと、AI への質問と回答、Issue・PR 単位の作業メモ、振り返りで残した学びを置く。OSS 本体のコードや、送る前の PR の差分はここに置かない。

```
oss/
  {project}/
    README.md      入口。概要、手元の環境、いまの作業、全記録へのリンク
    notes/         コードや仕組みを読んで分かったこと。1トピック1ファイル
    qa/            AI に質問してもらった回答。1質問1ファイル
    work/          Issue・PR 単位の作業メモ。1件1ファイル
    learnings.md   振り返りで残すと決めた学び。出典リンク付き
```

作業を始める前に、場面に対応するファイルを読む。

| 場面                                                    | 読む場所                                                    |
| ------------------------------------------------------- | ----------------------------------------------------------- |
| OSS を追加する、AI に質問した、コードを読んだ内容を残す | [guides/recording.md](guides/recording.md)                  |
| Issue・PR に取り組む、作業を終える                      | [guides/working.md](guides/working.md)                      |
| 中断した作業を再開する                                  | [guides/working.md「再開する」](guides/working.md#再開する) |
| 溜まった記録を振り返り、学びを残す                      | [guides/reviewing.md](guides/reviewing.md)                  |

## 不変条件

- AI の回答は `status: unverified` で記録し、根拠を書いてから `verified` か `wrong` にする。理由: 確かめていない回答が事実として残るのを防ぐ → [recording.md「確認状態」](guides/recording.md#確認状態)
- `unverified` の回答を `learnings.md` の出典にしない。`notes/` から参照するときは同じ行に「未確認」と書く → [recording.md「未確認の回答の扱い」](guides/recording.md#未確認の回答の扱い)
- `wrong` と分かった回答は消さず、「確認」節に正しい内容を書く。理由: 同じ質問で同じ誤りを受け取ったときに気づける → [recording.md「確認状態」](guides/recording.md#確認状態)
- 状態の正本は各ファイルの frontmatter。README の索引に状態を書かない。理由: 2か所に書くと食い違う → [recording.md「入口ファイル」](guides/recording.md#入口ファイル)
- 進行中の作業は README の「いまの作業」に載せ、終えたら外す。理由: 再開時にここから読み始める → [working.md「状態」](guides/working.md#状態)
- `learnings.md` の各項目に出典へのリンクを付ける → [reviewing.md「学びの書式」](guides/reviewing.md#学びの書式)
- 記録を作成・更新したら、リポジトリのルートで次がエラー0で終わることを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

  ```bash
  uv run oss/lint_oss_notes.py oss            # 検査
  uv run oss/lint_oss_notes.py oss --review   # 未確認の回答と進行中の作業の一覧
  ```

## サンプル

書こうとしているファイルに対応するサンプルだけを読み、書式と粒度をそろえる。`references/` は導入先の `oss/` と同じ構造で、架空の OSS `tinycsv` の記録を置いている。

| 書くもの                               | サンプル                                                                                                     |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 入口ファイル                           | [references/tinycsv/README.md](references/tinycsv/README.md)                                                 |
| 読んで分かったことのメモ               | [references/tinycsv/notes/quoting.md](references/tinycsv/notes/quoting.md)                                   |
| 確かめた回答（確かめていない部分あり） | [references/tinycsv/qa/2026-03-02-quote-escape.md](references/tinycsv/qa/2026-03-02-quote-escape.md)         |
| 誤りと分かった回答                     | [references/tinycsv/qa/2026-03-03-bom-handling.md](references/tinycsv/qa/2026-03-03-bom-handling.md)         |
| 未確認の回答                           | [references/tinycsv/qa/2026-03-05-streaming-memory.md](references/tinycsv/qa/2026-03-05-streaming-memory.md) |
| 進行中の作業メモ                       | [references/tinycsv/work/157-docs-quote-example.md](references/tinycsv/work/157-docs-quote-example.md)       |
| 終わった作業メモ                       | [references/tinycsv/work/142-bom-header.md](references/tinycsv/work/142-bom-header.md)                       |
| 学び                                   | [references/tinycsv/learnings.md](references/tinycsv/learnings.md)                                           |

## このテンプレートを編集するとき

テンプレート置き場（`core/oss-notes/`）で作業するときだけ従う。

- ルールの正本は `guides/`。本ファイルと `references/` にはルールを重複して書かず、リンクにする。
- プレースホルダは `{name}` のように `{}` で書く。
- 状態値、必須の節、ファイル名の規則を変えるときは、[recording.md](guides/recording.md)・[working.md](guides/working.md) の表と `lint_oss_notes.py` 冒頭の定数を同時に更新する。
- `guides/` / `references/` を変更したら、テンプレート置き場のルートで次を実行する。

  ```bash
  uv run core/oss-notes/lint_oss_notes.py --examples core/oss-notes/references
  ```

## 導入先固有の運用

OSS の clone を置く場所、質問に使う AI、振り返りの頻度など、導入先固有の運用はこの節に書き足す。
