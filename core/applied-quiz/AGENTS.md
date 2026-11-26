## `applied-quiz` の作業規約

複数の部分が同時に動くまとまりを、出題して学習者が答える形で学ぶ場所。用語1つの説明や、外で行った練習のログはここに置かない。

作業の前に、場面のガイドを読む。値の一覧は [guides/formats.md](guides/formats.md) だけを見る。

| 場面                                       | 読む場所                                         |
| ------------------------------------------ | ------------------------------------------------ |
| 問題を出す・回答を残す・レビューを頼まれた | [guides/quizzing.md](guides/quizzing.md)         |
| 完成した動きを読んで質問する               | [guides/walkthroughs.md](guides/walkthroughs.md) |
| 対話でまとまりを組み立てる                 | [guides/builds.md](guides/builds.md)             |
| 1つの部品を、動く状況で掘る                | [guides/spotlights.md](guides/spotlights.md)     |
| パス・frontmatter・lint の意味を確かめる   | [guides/formats.md](guides/formats.md)           |

## 不変条件

- 学習者が書くまで、クイズの回答本文とシナリオの `## 回答` を埋めない。理由: 学習者の文面が残らなくなる → [quizzing.md](guides/quizzing.md#禁止) / [spotlights.md](guides/spotlights.md#禁止)
- `resource/` には、聞かれた事実だけを書く。理由: 答えが混ざると、次に開いたとき先に出してしまう → [quizzing.md の禁止](guides/quizzing.md#禁止)
- バリアントを足すとき `base/` を書き換えない。不備は `base/QA.md` の改善案に残す → [walkthroughs.md](guides/walkthroughs.md#禁止)
- `status` / `level` / シナリオの `type` は、formats の表の値だけを使う → [formats.md](guides/formats.md#共通の値)
- `quiz/` と `walkthroughs/` の `area` は、領域フォルダの名前と一致させる → [formats.md の area](guides/formats.md#共通の値)
- 読み物の題材直下 README に `status` を置かない。進捗は `base/` とバリアントにある → [formats.md の読み物](guides/formats.md#読み物)
- 組み立ての判断メモに、採否台帳の `status` を付けない。理由: 練習中の記録だから → [formats.md の判断メモ](guides/formats.md#判断メモ)
- ファイルを作成・更新したら、リポジトリのルートで次がエラー 0 で終わることを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

  ```bash
  uv run applied-quiz/lint_applied_quiz.py applied-quiz
  ```

## サンプル

書こうとしているファイルに対応するサンプルだけを読む。`references/` は導入先の `applied-quiz/` と同じ構造で、土曜のベーカリー店頭が一通り読める状態（クイズは `answered`、読み物は `done`、組み立てとスポットライトは `in-progress`）。

| 書くもの                         | サンプル                                                                                                    |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| クイズ（`answered`）             | [QUESTION.md](references/quiz/counter/saturday-rush/QUESTION.md)                                            |
| 学習者の回答                     | [ANSWER.md](references/quiz/counter/saturday-rush/ANSWER.md)                                                |
| 聞かれた事実（クイズ）           | [oven-capacity.md](references/quiz/counter/saturday-rush/resource/oven-capacity.md)                         |
| 読み物の目次                     | [saturday-service](references/walkthroughs/counter/saturday-service/README.md)                              |
| 読み物の `base`                  | [base/README.md](references/walkthroughs/counter/saturday-service/base/README.md)                           |
| 完成した動き                     | [base/WALKTHROUGH.md](references/walkthroughs/counter/saturday-service/base/WALKTHROUGH.md)                 |
| 質問集                           | [base/QUESTIONS.md](references/walkthroughs/counter/saturday-service/base/QUESTIONS.md)                     |
| 質問のログと改善案               | [base/QA.md](references/walkthroughs/counter/saturday-service/base/QA.md)                                   |
| 1軸のバリアント                  | [holiday-rush/README.md](references/walkthroughs/counter/saturday-service/holiday-rush/README.md)           |
| バリアントの差分                 | [holiday-rush/WALKTHROUGH.md](references/walkthroughs/counter/saturday-service/holiday-rush/WALKTHROUGH.md) |
| バリアントの質問                 | [holiday-rush/QUESTIONS.md](references/walkthroughs/counter/saturday-service/holiday-rush/QUESTIONS.md)     |
| バリアントのログ                 | [holiday-rush/QA.md](references/walkthroughs/counter/saturday-service/holiday-rush/QA.md)                   |
| 組み立て（`in-progress`）        | [saturday-counter](references/builds/saturday-counter/README.md)                                            |
| 段階ファイル（名前は固定しない） | [01-situation.md](references/builds/saturday-counter/work/01-situation.md)                                  |
| 判断メモ                         | [01-pickup-window.md](references/builds/saturday-counter/decisions/01-pickup-window.md)                     |
| スポットライト（`in-progress`）  | [deck-oven](references/spotlights/deck-oven/README.md)                                                      |
| シナリオ（回答とレビューまで）   | [01-morning-recovery.md](references/spotlights/deck-oven/scenarios/01-morning-recovery.md)                  |
| 聞かれた事実（部品）             | [heat-recovery.md](references/spotlights/deck-oven/resource/heat-recovery.md)                               |

新しいクイズは `status: open`、`ANSWER.md` は見出しだけから始める。シナリオは `状況` と `問題` だけ埋める。

## このテンプレートを編集するとき

テンプレート置き場（`core/applied-quiz/`）で作業するときだけ従う。

- ルールの正本は `guides/`、値の正本は [guides/formats.md](guides/formats.md)。本ファイルと `references/` には表を重複して書かず、リンクにする。
- パスの印は `{area}` と `{slug}` だけを使う。
- 状態値・見出し・必須ファイルを変えるときは、[formats.md](guides/formats.md) の表と `lint_applied_quiz.py` の定数を同時に更新する。
- `guides/` / `references/` を変更したら、テンプレート置き場のルートで次を実行する。

  ```bash
  uv run core/applied-quiz/lint_applied_quiz.py --examples core/applied-quiz/references
  ```

## 導入先固有の運用

領域フォルダの名前を、この節に列挙する。列挙が空でも、作ったフォルダ名が `area` の正になる。
