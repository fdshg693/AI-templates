# クイズを出す

新しい問題を作るとき、学習者の回答を `ANSWER.md` に残すとき、レビューを頼まれたときに読む。状態値は [formats.md のクイズ](formats.md#クイズ) が正本。

学習単位は、1つの用語ではなく、複数の部分が同時に動くまとまりである。

## 作るもの

- `quiz/{area}/{slug}/QUESTION.md` — 問題。`status` はここ
- `quiz/{area}/{slug}/ANSWER.md` — 学習者の回答
- `resource/` — 学習者に聞かれた事実があるときだけ

書き方の見本は [土曜の朝の問題](../references/quiz/counter/saturday-rush/QUESTION.md)、[学習者の回答](../references/quiz/counter/saturday-rush/ANSWER.md)、[聞かれた事実](../references/quiz/counter/saturday-rush/resource/oven-capacity.md)。

## 手順

1. `{area}` のフォルダを作り、その名前を `QUESTION.md` の `area` にも書く。`{slug}` は英小文字・数字・ハイフン。
2. `QUESTION.md` を `status: open` で作る。`summary` は1文、`level` は [formats.md の level](formats.md#共通の値) のどれか1つ。本文は `## 背景`、`## 動く条件`、`## 設問` の順にする。動く条件には、同時に動いている部分と、崩してはいけない結果を書く。設問は、次に誰が何に触るかを答えられる問いにする。
3. `ANSWER.md` は `# 回答` の見出しだけにする。
4. 学習者が答えたら、その文面を見出しの下へ写し、`status` を `answered` にする。文面を言い換えない。
5. レビューを頼まれたら、`ANSWER.md` に `## レビュー` を足してから講評を書き、`status` を `reviewed` にする。
6. 事実を聞かれたら、`resource/` にファイルを足す。聞かれた測定・制約・名前だけを書き、設問への結論は書かない。
7. 問題を追加・更新したら、ルートで [AGENTS.md](../AGENTS.md) の検査を実行する。

## 禁止

- 依頼の前に `ANSWER.md` の見出し以外へ文章を書く。理由: 学習者の回答が残らなくなる。
- `resource/` に、その問題の答えや、部分のつなぎ方の結論を書く。理由: 次に開いたとき、答えを先に出してしまう。

## 完了条件

- [ ] `QUESTION.md` に `## 設問` があり、`area` がフォルダ名と一致する
- [ ] `status` が [formats.md の判定順](formats.md#クイズ) と `ANSWER.md` の中身で一致している
- [ ] `open` のあいだ、`ANSWER.md` は見出しだけである
- [ ] lint がエラー 0 で終わる
