## `applied-quiz` の作業規約

複数の部分が同時に動いて、はじめて意味があるまとまりを、解く・読む・組み立てる・部品を掘る、の4活動で学ぶ場所。学習リポジトリ全体、外で行った練習ログのレビュー、リポジトリの採否台帳は、ここに置かない。

作業を始める前に、場面に対応するガイドを読む。書式の表は [guides/format.md](guides/format.md) だけを見る。

| 場面                                             | 読む場所                                     |
| ------------------------------------------------ | -------------------------------------------- |
| 動くまとまりの問題を出す・条件を出して答えさせる | [guides/solving.md](guides/solving.md)       |
| 完成して動いているものを読ませ、質問する         | [guides/reading.md](guides/reading.md)       |
| 対話でまとまりを一段ずつ作る                     | [guides/assembling.md](guides/assembling.md) |
| 1つの部品を、動いている状況の問題で掘る          | [guides/digging.md](guides/digging.md)       |
| パス・frontmatter・見出し・lint の意味を確かめる | [guides/format.md](guides/format.md)         |

## 不変条件

- 解く・読む・部品を掘るでは、頼まれるまで答えの本文を書かない。理由: 先に書くと、学習者の文面が残らない → [solving.md「守ること」](guides/solving.md#守ること)
- `unanswered` のあいだは `## 学習者の答え` を置かず、残すときはその見出しを最後にして学習者の文面だけを書く。理由: 空の答え欄は、まだ残していないのに答えの場所が先に見える → [format.md「共通」](guides/format.md#共通)
- 聞いた事実は、解くファイルと対の事実ファイルにだけ書き、そこへ答えを書かない。理由: 答えが混ざると、次に開いたときに先に出てしまう → [solving.md「守ること」](guides/solving.md#守ること)
- 読む活動は、題材ごとに基本を1本にする。別の題材は別の `{slug}` で置く。派生は軸を1つだけにし、差分だけを書き、その基本の原稿は書き換えない。理由: 同じ題材の基本を書き換えると、変える前の文面が残らない → [reading.md「守ること」](guides/reading.md#守ること)
- 組み立ての判断は学習者がする。決まる前の判断ファイルは置かない。判断メモの `status` は `recorded` だけにする。理由: このメモは練習の記録であり、採否台帳ではない → [assembling.md「守ること」](guides/assembling.md#守ること)
- 部品を掘るとき、具体名は掘る部品1つだけにする。周りは役割の名前で書く。理由: 周りまで具体名にすると、掘っている部品がどれか分からない → [digging.md「守ること」](guides/digging.md#守ること)
- 学習リポジトリ全体、外の練習ログのレビュー、採否台帳は、活動ファイルに置かない。用語だけの解説は `docs/` に置く。理由: 活動ファイルは、部分が同時に動くまとまりのファイルである → [format.md「対象外」](guides/format.md#対象外)
- ファイルを作成・更新したら、リポジトリのルートで検査がエラー0で終わることを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

  ```bash
  uv run applied-quiz/lint_applied_quiz.py applied-quiz
  ```

## サンプル

書こうとしているファイルに対応するサンプルだけを読む。`references/` は導入先の `applied-quiz/` と同じ構造で、土曜のベーカリー店頭について、答えを残したあとの状態である。

| 書くもの                        | サンプル                                                                                                       |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------- |
| 解く（`answered`）              | [saturday-storefront.md](references/quiz/saturday-storefront.md)                                               |
| 聞かれた事実                    | [saturday-storefront-facts.md](references/quiz/saturday-storefront-facts.md)                                   |
| 読む・基本（`answered`）        | [saturday-storefront.md](references/walkthroughs/saturday-storefront.md)                                       |
| 読む・派生（軸は1つ、差分だけ） | [saturday-storefront--before-open-calls.md](references/walkthroughs/saturday-storefront--before-open-calls.md) |
| 組み立て（`assembled`）         | [saturday-storefront.md](references/builds/saturday-storefront.md)                                             |
| 判断メモ（決めたあと）          | [saturday-storefront--handoff-window.md](references/builds/saturday-storefront--handoff-window.md)             |
| 部品を掘る（`answered`）        | [oven.md](references/spotlights/oven.md)                                                                       |

新しい問題を始めるときは、答えは空（`## 学習者の答え` を置かない）にし、判断ファイルは置かない。

## このテンプレートを編集するとき

テンプレート置き場（`core/applied-quiz/`）で作業するときだけ従う。

- ルールの正本は `guides/`、書式の正本は [guides/format.md](guides/format.md)。本ファイルと `references/` には表を重複して書かず、リンクにする。
- プレースホルダは `{name}` のように `{}` で書く。
- `type`・`status`・必須見出しを変えるときは、[format.md](guides/format.md) の表と `lint_applied_quiz.py` の定数（ファイル冒頭の「guides/format.md の表と同期する」の範囲）を同時に更新する。
- `guides/` / `references/` を変更したら、テンプレート置き場のルートで次を実行する。

  ```bash
  uv run core/applied-quiz/lint_applied_quiz.py --examples core/applied-quiz/references
  ```

## 導入先固有の運用

題材の分野など、導入先固有の運用はこの節に書き足す。
