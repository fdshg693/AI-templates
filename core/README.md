# テンプレート本体

AI コーディングエージェント（AGENTS.md / CLAUDE.md）と一緒に使うリポジトリ運用のテンプレートです。特定の言語・フレームワーク・ツールに依存せず、必要なものを自分のリポジトリにコピーして使います。

各テンプレートは、場面別のルールと手順（`guides/`）、導入先と同じ構造の記入例（`references/`）、成果物を検査するスクリプトを基本構成とします。

## 一覧

- [learning-template/](learning-template) — 学習用リポジトリのテンプレート。学習方法をリポジトリ構造とAI向け指示ファイルで強制する。考え方（`guides/`）、コピー先と同じ構造の参考パターン（`references/`）、移植後の検査スクリプト（`lint_learning_repo.py`）で構成。
- [applied-quiz/](applied-quiz) — 複数の部分が同時に動いて、はじめて意味があるまとまりを、解く・読む・組み立てる・部品を掘る、の4活動で学ぶテンプレート。単一概念の学習リポジトリ全体の形は learning-template が担当する。書式（`guides/`）、記入例（`references/`）、検査（`lint_applied_quiz.py`）で構成。
- [plans/](plans) — 既存コードベースに機能を追加する際のプラン運用。書式・`status`・依存関係・スナップショット、整合性チェック用スクリプト（`lint_plans.py` / `snapshot_plan.py`）を含む。
- [knowledge-vault/](knowledge-vault) — 調べて・比べて・判断していく活動の記録を、長期間・大量になっても AI と人間が使える状態に保つ情報集約テンプレート。frontmatter 付き Markdown を正本にし、スキーマ（`schema.py`）・検証・自動生成のダッシュボード・SQLite 全文検索索引・重複チェック・見送り台帳への圧縮を組み合わせる。考え方（`guides/`）と、コピー先と同じ構造の実例一式（`references/`、検証は `references/tools/vault/validate.py`）で構成。
- [decisions/](decisions) — 設計判断を1判断＝1ファイルで残す最小テンプレート（ADR）。`status`（proposed / accepted / rejected / superseded）と置き換え関係の整合を `lint_decisions.py` で検査する。
- [repo-plans/](repo-plans) — 新規リポジトリを立ち上げるための計画運用。仕様・技術選定 → 最小実装 → 土台整備の3フェーズで進める。計画の書式（`guides/plan-format.md`）と整合性チェック用スクリプト（`lint_repo_plans.py`）を含む。
- [practice-review/](practice-review) — 外部の練習相手（ChatGPT など）との練習セッションのエクスポートを取り込み、未レビュー分だけをレビューしてフィードバック・まとめ・次の題材を出す運用（主な用途は外国語会話の練習）。セッションの `unreviewed` / `reviewed`、出力の `current` / `superseded` と状態バナー・自動生成のダッシュボード、検査・運用スクリプト（`lint_practice_review.py` / `practice.py`）を含む。
- [threads/](threads) — 複数プランにまたがる大規模な変更を「スレッド」単位で束ねるテンプレート。所属プラン・予定順・実行中に判明した事実・仕様変更・手戻りの経緯を記録し、プラン ⇔ スレッドの双方向の関連付けを `lint_threads.py` で検査する。plans の取り込みとリンクのセットアップは [threads の README](threads/README.md#同梱スクリプト) を参照。
- [spoken-script/](spoken-script) — 独り語りや対談を Markdown で保存する読み上げ台本テンプレート。雛形、任意のコレクション所属の検証、音声化に渡す話者・発話の JSON 抽出を含む。

## 使い方

1. 使いたいテンプレートを選び、そのフォルダの `README.md` を読む。
2. README の導入手順に従い、必要なファイルを対象リポジトリにコピーする。
3. プレースホルダやドメイン固有の記述を対象リポジトリ向けに書き換える。

導入後の運用を見たり試したりするには、[スターター一覧](../starter/README.md#一覧)を参照。
