# applied-quiz

複数の部分が同時に動いて、はじめて意味があるまとまりを、解く・読む・組み立てる・部品を掘る、の4活動で学ぶテンプレート。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

- **対象**: AGENTS.md / CLAUDE.md を読むエージェントと作業する、個人の学習用リポジトリ。題材の分野は問わない（同梱スクリプトは Python 標準ライブラリのみ）。
- **含まれるもの**: 4活動のガイド、土曜のベーカリー店頭の記入例、検査スクリプト。問題を自動で作るスクリプトは含まない。エージェント向けの規則は [AGENTS.md](AGENTS.md)。

## 前提と限界

- 互いに作用する複数の部品を題材に、エージェントとの対話で学習者が答えや組み立て方を考える。組み立ての判断メモには練習中の選択を残す。
- 用語を1つ調べて意味を確認するだけなら、4活動のための記録を用意する負担が大きい。扱う題材の範囲は [書式ガイド](guides/format.md#対象外)を参照。

## 導入手順

1. 次を導入先リポジトリの `applied-quiz/` にコピーする。この README はコピーしない。

   | コピーするもの                               | 内容                                                                                      |
   | -------------------------------------------- | ----------------------------------------------------------------------------------------- |
   | [AGENTS.md](AGENTS.md)                       | エージェント向けの運用ルール（入口）                                                      |
   | [CLAUDE.md](CLAUDE.md)                       | `@./AGENTS.md` を読み込むだけ（Claude Code 用）                                           |
   | [guides/](guides)                            | 場面別ガイド。書式の正本は [guides/format.md](guides/format.md)                           |
   | [references/](references)                    | 記入例（導入先の `applied-quiz/` と同じ構造）。このまま置き、AGENTS.md のサンプルから辿る |
   | [lint_applied_quiz.py](lint_applied_quiz.py) | 4活動の検査                                                                               |

2. 導入時に置き換える `{name}` 形式のプレースホルダは無い。[guides/format.md](guides/format.md) の `{slug}`、`{axis}`、`{note}` はファイル名の形であり、題材を作るときに名前へ読み替える。
3. ルートの `AGENTS.md`（または `CLAUDE.md`）に「動くまとまりを、解く・読む・組み立てる・部品を掘るときは `applied-quiz/AGENTS.md` に従う」と1行足す（Claude Code ならルート `CLAUDE.md` に `@applied-quiz/AGENTS.md` でもよい）。サブフォルダの AGENTS.md は、ルートで作業するエージェントに自動では読まれないため。
4. リポジトリのルートで検査する。活動フォルダがまだ無くてもエラーにはしない。

   ```bash
   uv run applied-quiz/lint_applied_quiz.py applied-quiz
   ```

5. 最初の問題は、[AGENTS.md](AGENTS.md) の「サンプル」にある初期状態（答えは空、判断ファイルは置かない）で書き始める。

ガイドはコピーした `applied-quiz/guides/` を正本にする。同じリポジトリの別の場所へガイドを複製しない。

## 同梱スクリプト

リポジトリのルートで実行する。

```bash
uv run applied-quiz/lint_applied_quiz.py applied-quiz
```

エラーは `path:line:` 形式で、エラーがあると終了コードは 0 以外になる。`uv` が無ければ `python` でよい。テンプレート置き場で記入例を検査するコマンドは [AGENTS.md](AGENTS.md) の「このテンプレートを編集するとき」にある。
