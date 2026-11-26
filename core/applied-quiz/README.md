# applied-quiz

複数の部分が同時に動いて、はじめて意味があるまとまりを、クイズで学ぶためのテンプレートです。解く、完成した動きを読んで質問する、対話で組み立てる、1つの部品を状況のクイズで掘る、の4つを同じフォルダに置きます。

単一の概念を読む学習リポジトリの形は別テンプレート `learning-template`、外で行った練習ログのレビューは別テンプレート `practice-review` で扱います。組み立ての途中に残す判断メモは練習の記録であり、リポジトリの採否台帳 `decisions` とは別です。

- **対象**: AGENTS.md / CLAUDE.md を読むエージェントと作業する、個人の学習用リポジトリ。題材の分野は問いません（同梱スクリプトは Python 標準ライブラリのみ）。
- **含まれるもの**: 4活動のフォルダの形、frontmatter の状態値、記入例、検査スクリプト。問題を自動で作るスクリプトは含みません。

## 導入手順

1. 次を導入先リポジトリの `applied-quiz/` にコピーする。この README はコピーしない。

   | コピーするもの                               | 内容                                                                                      |
   | -------------------------------------------- | ----------------------------------------------------------------------------------------- |
   | [AGENTS.md](AGENTS.md)                       | エージェント向けの運用ルール（入口）                                                      |
   | [CLAUDE.md](CLAUDE.md)                       | `@./AGENTS.md` を読み込むだけ（Claude Code 用）                                           |
   | [guides/](guides)                            | 場面別ガイド。値の正本は `guides/formats.md`                                              |
   | [references/](references)                    | 記入例（導入先の `applied-quiz/` と同じ構造）。このまま置き、AGENTS.md のサンプルから辿る |
   | [lint_applied_quiz.py](lint_applied_quiz.py) | 4活動の検査                                                                               |

2. コピーしたファイルに、導入時へ置換する印は残っていない。ガイドがパスを `{area}` と `{slug}` と書くので、題材を作るときにフォルダ名へ読み替える。
3. ルートの `AGENTS.md`（または `CLAUDE.md`）に「動くまとまりをクイズで学ぶときは `applied-quiz/AGENTS.md` に従う」と1行足す（Claude Code ならルート `CLAUDE.md` に `@applied-quiz/AGENTS.md` でもよい）。サブフォルダの AGENTS.md は、ルートで作業するエージェントに自動では読まれないため。
4. リポジトリのルートで検査する。活動フォルダがまだ無くてもエラーにはしない（警告だけ出る）。

   ```bash
   uv run applied-quiz/lint_applied_quiz.py applied-quiz
   ```

5. 最初の題材は、[AGENTS.md](AGENTS.md) のサンプルから近いファイルを1つ開き、同じ見出しと frontmatter で空の状態（クイズなら `open`）から書き始める。

ガイドはコピーした `applied-quiz/guides/` を正本にする。同じリポジトリの別の場所へガイドを複製しない。

## 同梱スクリプト

リポジトリのルートで実行する。

```bash
uv run applied-quiz/lint_applied_quiz.py applied-quiz                              # 導入先の4活動を検査
uv run applied-quiz/lint_applied_quiz.py --examples applied-quiz/references        # テンプレート編集時: 記入例を検査
```

エラーは `path:line:` 形式で、エラーがあると終了コードは 0 以外になる。`uv` が無ければ `python` でよい。
