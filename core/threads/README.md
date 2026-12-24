# threads

複数のプランにまたがる大規模な変更を「スレッド」単位で束ねる運用テンプレート。スレッドはトピックごとに、所属プランとその予定順、実装中に判明した事実・仕様変更・手戻りの経緯を時系列で残す。プランそのものは [plans](../plans) テンプレートを `threads/planning/` として内包して使う。

- **対象**: AGENTS.md / CLAUDE.md を読むコーディングエージェントと、複数プランに分かれる作業をするリポジトリ。言語・フレームワークは問わない。
- **含まれるもの**: スレッドの書式（`00-thread.md` と追記のみの `log.md`、`status` 4値、経緯の種別6値）、プランとの双方向の関連付け（`plans:` ⇔ `thread:`）、実行中の追記とクローズ時の後片付けのルール、整合性チェックのスクリプト。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 前提と限界

- 複数のプランを扱い、スレッドと所属プランの相互参照を保ちながら、予定の変更や手戻りの経緯を追記する。
- 1プランで完結する作業では、同じ経緯を二重に管理することになる。スレッドを立てる条件は [スレッド作成ガイド](guides/thread-writing.md#スレッドを立てる基準)を参照。

## 導入手順

1. 導入先リポジトリのルートで実行する。`threads/` に置かれ、[plans](../plans/README.md) も `threads/planning/` に一緒に入る。

   ```bash
   skill-tools templates install threads
   ```

   skill-tools を使わないなら、テンプレート集のルートで次を実行する。`core/threads/planning/` は `core/plans` への Junction（コミットされていない）なので、フォルダごとではなくファイルを指定してコピーする。

   ```bash
   mkdir -p {dest}/threads/planning
   cp -r core/threads/AGENTS.md core/threads/CLAUDE.md core/threads/guides core/threads/references core/threads/lint_threads.py {dest}/threads/
   cp -r core/plans/. {dest}/threads/planning/
   rm {dest}/threads/planning/README.md {dest}/threads/planning/CHANGELOG.md {dest}/threads/planning/template.toml
   ```

   更新のしかたと、整形ツールの対象から外す設定は[共通の手順](../README.md#使い方)にある。

2. （任意）plans の README の手順2に従い、Claude Code 用の進め方を `threads/planning/AGENTS.md` の「導入先固有の運用」節へ書き写す。
3. ルートの `AGENTS.md`（または `CLAUDE.md`）に「プランの作成・実行と、複数プランにまたがる作業は `threads/AGENTS.md` に従う」と1行足す（Claude Code ならルート `CLAUDE.md` に `@threads/AGENTS.md` でもよい）。サブフォルダの AGENTS.md は、ルートで作業するエージェントに自動では読まれないため。
4. リポジトリのルートで検査を実行し、エラーが出ないことを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

   ```bash
   uv run threads/lint_threads.py threads
   uv run threads/planning/lint_plans.py threads/planning
   ```

### plans を単独で導入済みのリポジトリへ追加する

既存の `plans/` を `threads/planning/` へ移してから threads を導入する。導入先のルートで実行する。

```bash
mkdir -p threads
git mv plans threads/planning
skill-tools templates install plans --to threads/planning
skill-tools templates install threads
```

2 つ目の `install` までに衝突が出たら、[共通の手順](../README.md#使い方)に従って片付ける。skill-tools を使わないなら、`git mv` のあと、手順1の手動コピーのうち `{dest}/threads/` へコピーする `cp` だけを実行する。

ルートの指示ファイルにある `plans/AGENTS.md` の1行を、手順3の `threads/AGENTS.md` の1行に差し替える。既存のプランは `thread:` を持たないまま使える（スレッドに所属させるときに足す）。

`{dest}` は導入先リポジトリのパス。他に置き換えるプレースホルダは無い。

## 同梱スクリプト

導入先のリポジトリのルートで実行する。

```bash
uv run threads/lint_threads.py threads                         # スレッドの検査（エラーは path:line: 形式、非0終了）
uv run threads/planning/lint_plans.py threads/planning         # プランの検査（plans の同梱スクリプト）
uv run threads/lint_threads.py --examples threads/references   # テンプレート編集時: 記入例自体を検査
```

テンプレート集の中でだけ使うもの（テンプレート集のルートで実行）:

```bash
uv run core/threads/link_plans.py           # core/threads/planning -> core/plans の Junction を作る・直す（clone 後に1回）
uv run core/threads/link_plans.py --check   # 状態だけ確認
```
