# plans

既存コードベースに機能を追加する前に、AIコーディングエージェントと一緒に「実装プラン」を書き、実行し、片付けるための運用テンプレート。1機能 = 1サブフォルダ（または小さい機能なら1ファイル）。

- **対象**: AGENTS.md / CLAUDE.md を読むコーディングエージェントと作業するリポジトリ。言語・フレームワークは問わない。
- **含まれるもの**: プランの書式（5点フォーマット・OKF準拠frontmatter・`status` と `steps`・依存関係）、途中で止める・組み替える・報告して終わらせる手順、progress（調査の生データと判断の詳細）、整合性チェックのスクリプト。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 前提と限界

- Markdown のプランを実装手順の正本にし、着手・完了に合わせて状態を更新して整合性を検査する。更新のタイミングは [実行ガイド](guides/plan-execution.md#実行中に必ず行うこと)を参照。
- 誤字修正のように差分だけで手順と完了が分かる作業では、プランを作って更新する負担が大きい。

## 導入手順

1. 導入先リポジトリのルートで実行する。`plans/` に置かれる。

   ```bash
   skill-tools templates install plans
   ```

   skill-tools を使わないなら、このフォルダを `plans/` へコピーし、`README.md`・`CHANGELOG.md`・`template.toml` を消す。

   差分レビューに使う `review` スキルも一緒に入る（skill-tools 0.30.0 以降）。要らなければ `--no-deps` を付ける。無くても手順は変わらない。レビューの出力は `temp/` にできるので、`.gitignore` に入れる。

   更新のしかたと、整形ツールの対象から外す設定は[共通の手順](../README.md#使い方)にある。

2. （任意）Claude Code でサブエージェント・スキルを使って進めるなら、[guides/claude-code-execution.md](guides/claude-code-execution.md) を参考に、導入先にあるスキル・サブエージェントに合わせて `plans/AGENTS.md` の「導入先固有の運用」節へ書き写す。Claude Code を使わないなら、このファイルは削除してよい（skill-tools で導入したなら、削除のあと `skill-tools templates update plans --local plans/guides/claude-code-execution.md` を実行すると、以後の更新で衝突にならない）。
3. ルートの `AGENTS.md`（または `CLAUDE.md`）に「機能実装前のプランは `plans/AGENTS.md` に従う」と1行足す（Claude Code ならルート `CLAUDE.md` に `@plans/AGENTS.md` でもよい）。サブフォルダの AGENTS.md はルートで作業するエージェントに自動では読まれないため。repo-plans から移る場合は、ルートの repo-plans への参照を外すのと同じ変更で、この1行を足す。
4. リポジトリルートで lint を実行し、エラーが出ないことを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

   ```bash
   uv run plans/lint_plans.py plans
   ```

## 同梱スクリプト

リポジトリルートで実行する。

```bash
uv run plans/lint_plans.py plans                          # 整合チェック（エラーは path:line: 形式、非0終了）
uv run plans/lint_plans.py plans --only {path}...         # 指定したファイルが属するプランの問題だけを出す（pre-commit 向け）
uv run plans/lint_plans.py --examples plans/references    # テンプレート編集時: サンプル自体を検査
```

使い方の詳細は [guides/plan-writing.md](guides/plan-writing.md) の「整合性チェック」節。
