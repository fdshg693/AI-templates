# plans

既存コードベースに機能を追加する前に、AIコーディングエージェントと一緒に「実装プラン」を書き、実行し、片付けるための運用テンプレート。1機能 = 1サブフォルダ（または小さい機能なら1ファイル）。

- **対象**: AGENTS.md / CLAUDE.md を読むコーディングエージェントと作業するリポジトリ。言語・フレームワークは問わない。
- **含まれるもの**: プランの書式（5点フォーマット・OKF準拠frontmatter・`status` と `steps`・依存関係）、途中で止める・組み替える・報告して終わらせる手順、progress（調査の生データと判断の詳細）、整合性チェックのスクリプト、同じプランへの同時の着手を防ぐロック（任意）。

他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)。

## 前提と限界

- Markdown のプランを実装手順の正本にし、着手・完了に合わせて状態を更新して整合性を検査する。更新のタイミングは [実行ガイド](guides/plan-execution.md#実行中に必ず行うこと)を参照。
- 誤字修正のように差分だけで手順と完了が分かる作業では、プランを作って更新する負担が大きい。
- 進捗はプランのファイルに書くので、マージするまで別のブランチからは見えない。複数の端末やエージェントで進めるなら、[着手のロック](guides/plan-lock.md)で、着手者と進捗のあるブランチを共有できる。使わなければ手順は変わらない。
- ロックは規約で守る。取らずに始めた作業は止められない。
- Claude Code のクラウド環境では、ブランチ以外への push が拒否されるので、ロックの着手・解放・引き取り・削除ができない。プランの作成・実行・lint などロック以外は制限なく使える。進め方は[ガイド](guides/plan-lock.md#claude-code-のクラウド環境)にある。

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
4. （任意）複数の端末・作業ツリー・エージェントで進めるなら、[guides/plan-lock.md「有効にする」](guides/plan-lock.md#有効にする)に従い、着手者名を決めて「導入先固有の運用」節に 1 行足す。git 2.29 以降が要る。着手者名やブランチ名は、リポジトリを読める全員に見える。
5. リポジトリルートで lint を実行し、エラーが出ないことを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

   ```bash
   uv run plans/lint_plans.py
   ```

## 同梱スクリプト

リポジトリルートで実行する。

```bash
uv run plans/lint_plans.py                                # 整合チェック（エラーは path:line: 形式、非0終了）
uv run plans/lint_plans.py --only {path}...               # 指定したファイルが属するプランの問題だけを出す（pre-commit 向け）
uv run plans/lint_plans.py --examples plans/references    # テンプレート編集時: サンプル自体を検査
uv run plans/plan_lock.py --help                          # 着手のロック（任意）の使い方
```

使い方の詳細は [guides/plan-writing.md](guides/plan-writing.md) の「整合性チェック」節と、[guides/plan-lock.md](guides/plan-lock.md)。
