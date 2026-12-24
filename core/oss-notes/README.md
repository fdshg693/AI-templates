# oss-notes

OSS を読んで学び、貢献するときの記録を、OSS ごとのフォルダに構造的に置いて振り返るためのテンプレート。読んで分かったこと、AI への質問と回答、Issue・PR 単位の作業メモ、そこから残した学びを扱う。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

- **対象**: AGENTS.md / CLAUDE.md を読むエージェントと一緒に OSS を読み、Issue や PR に取り組む個人。OSS の言語・規模は問わない。
- **含まれるもの**: 4種類の記録の書式、AI の回答の確認状態（未確認・確認済み・誤り）と作業の状態、再開と振り返りの手順、書式と相互参照を検査して振り返りの対象を一覧するスクリプト。

## 前提と限界

- 記録は自分のメモ用リポジトリに置く。OSS 本体の clone や fork の中に置く使い方は扱わない。メモが PR に混ざるのを防ぐため。
- AI の回答を確かめるのは利用者とエージェントである。スクリプトが検査するのは、確認の記録が書式どおりにあるかまでで、根拠の正しさは検査しない。
- 状態は手で更新する。GitHub の Issue・PR の状態とは同期しない。
- 記録は OSS ごとに分かれる。複数の OSS にまたがる学びをまとめる場所は持たない。
- 記録が数百件を超えたときの検索の仕組みは持たない。エディタや `rg` の検索で探す。

## 導入手順

1. 導入先リポジトリのルートで実行する。`oss/` に置かれる。

   ```bash
   skill-tools templates install oss-notes
   ```

   skill-tools を使わないなら、このフォルダを `oss/` へコピーし、`README.md`・`CHANGELOG.md`・`template.toml` を消す。

   対話しながらコードを読むための `learning-codebase` スキルも一緒に入る（skill-tools 0.30.0 以降）。要らなければ `--no-deps` を付ける。無くても手順は変わらない。

   更新のしかたと、整形ツールの対象から外す設定は[共通の手順](../README.md#使い方)にある。

   置き換えが必要なプレースホルダは無い。フォルダ名を `oss/` 以外にする場合は、`--to <フォルダ>` を付けて導入し、`AGENTS.md` とガイドにあるコマンドの `oss` を読み替える。clone の置き場所など固有の運用は、`oss/AGENTS.md` の「導入先固有の運用」節に書く。

2. ルートの `AGENTS.md`（または `CLAUDE.md`）に「OSS を読む・質問する・Issue や PR に取り組むときは `oss/AGENTS.md` に従って記録する」と1行足す（Claude Code ならルート `CLAUDE.md` に `@oss/AGENTS.md` でもよい）。サブフォルダの AGENTS.md は、ルートで作業するエージェントに自動では読まれないため。
3. リポジトリのルートで検査を実行し、エラーが出ないことを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

   ```bash
   uv run oss/lint_oss_notes.py oss
   ```

4. 最初の OSS を1件追加する。手順は `oss/guides/recording.md` の「OSS を追加する」。

## 同梱スクリプト

リポジトリのルートで実行する。

```bash
uv run oss/lint_oss_notes.py oss                         # 記録の検査（エラーは path:line: 形式、非0終了）
uv run oss/lint_oss_notes.py oss --review                # 未確認の回答と進行中の作業を一覧する
uv run oss/lint_oss_notes.py --examples oss/references   # テンプレート編集時: 記入例自体を検査
```
