# 完成した動きを読む

すでに動いているまとまりを読み、分からないところを質問するときに読む。学習者は組み立てない。質問する。状態値は [formats.md の読み物](formats.md#読み物) が正本。

## 作るもの

```text
walkthroughs/{area}/{slug}/README.md
walkthroughs/{area}/{slug}/base/README.md
walkthroughs/{area}/{slug}/base/WALKTHROUGH.md
walkthroughs/{area}/{slug}/base/QUESTIONS.md
walkthroughs/{area}/{slug}/base/QA.md
walkthroughs/{area}/{slug}/（バリアント）/   # 同じ4ファイル。軸は1つ
```

`resource/` は、学習者に聞かれた事実があるとき、そのフォルダの中に置く。

見本は [土曜の店頭](../references/walkthroughs/counter/saturday-service/README.md)。平常は [base](../references/walkthroughs/counter/saturday-service/base/WALKTHROUGH.md)、量だけを変えた軸は [holiday-rush](../references/walkthroughs/counter/saturday-service/holiday-rush/WALKTHROUGH.md)。

## 手順

1. 題材直下の `README.md` に `summary` と `area` を書く。`status` は置かない。本文に `## バリアント` を置き、フォルダ・内容・`level`・`status` の表を書く。行の `level` と `status` は、そのフォルダの README と同じ語にする。
2. `base/` に4ファイルを置く。`README.md` の `status` は作り始めは `unread`。`WALKTHROUGH.md` は次の順で、完成した動きを書く。
   - `## 全体の流れ`
   - `## 動いている手順`
   - `## 部分の役割`
   - `## 判断の要約`
3. `QUESTIONS.md` は回答を書かず、下のカテゴリごとに ID 付きのチェックリストにする。ID はフォルダごとに `Q01` から振る。易しい順に、各カテゴリ 2〜4 問。使わないカテゴリは省略してよい。疑問が起きそうな箇所から、`WALKTHROUGH.md` に `(→ Q01)` と ID を添える。
4. `QA.md` は空で始める。学習者が質問したら、質問集の ID を見出しにして回答を追記する（自由な質問は `F01` から）。答えた項目のチェックを `QUESTIONS.md` に付ける。`status` を `reading` にし、一通り終えたら `done` にする。
5. バリアントは、変える軸を1つ決めてフォルダを作る。`variant` はフォルダ名と一致させる。`WALKTHROUGH.md` は次の順で、変わった点だけを書く。
   - `## 対応表`
   - `## 変わった点`
   - `## 判断の要約`
6. 題材直下の表に、そのバリアントの行を足す。質問は、`base/` を読んでも答えられないものだけにする。
7. 読み物を追加・更新したら、ルートで [AGENTS.md](../AGENTS.md) の検査を実行する。

## 質問のカテゴリ

| カテゴリ | 聞くこと                           |
| -------- | ---------------------------------- |
| 理解     | 各部分の役割と、ものの流れ         |
| なぜ     | そのつなぎ方を選んだ理由           |
| 崩れ方   | 境界、取り違え、抜け、想定外の入力 |
| 負荷     | 量がふえたとき、どこが先に詰まるか |
| 別案     | 他のつなぎ方にすると、何が残るか   |
| 変化     | 条件が1つ増えたら、どこを変えるか  |

## 禁止

- バリアントを作るときに `base/` のファイルを書き換える。理由: 差分が追えなくなる。`base/` の不備は、`base/QA.md` に `## 改善案` として残す。
- 質問の答えとして `WALKTHROUGH.md` を直す。理由: 最初に読んだ完成形と、あとから足した説明が区別できなくなる。不備は `QA.md` の改善案に残す。
- `resource/` に、完成形の結論を書き写す。理由: 調査と本文が混ざると、次の質問で先に結論を出してしまう。

## 完了条件

- [ ] 題材直下の README に `status` が無く、バリアント表の語が各 README と一致する
- [ ] `base/` と各バリアントに4ファイルがあり、バリアントの本文は差分だけである
- [ ] バリアントの `variant` がフォルダ名と一致する
- [ ] lint がエラー 0 で終わる
