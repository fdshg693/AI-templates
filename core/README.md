# テンプレート本体

AI コーディングエージェント（AGENTS.md / CLAUDE.md）と一緒に使うリポジトリ運用のテンプレートです。必要なものを自分のリポジトリに導入して使います。[キット系](#キット系)を除き、特定の言語・フレームワーク・ツールに依存しません。

各テンプレートは、場面別のルールと手順（`guides/`）、導入先と同じ構造の記入例（`references/`）、成果物を検査するスクリプトを基本構成とします。キットは、1 種類のリポジトリに要る規約・道具の設定・検査・CI を、ほかのテンプレートと合わせて 1 回で入れるものです。

## 一覧

### 場面から選ぶ

| 場面                                                                                | テンプレート                                     | スターター                                                                             |
| ----------------------------------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------- |
| 既存コードに機能を足す前に実装手順を決めたい                                        | [plans](plans/README.md)                         | —                                                                                      |
| 新しいリポジトリの仕様、技術、実装順を決めたい                                      | [repo-plans](repo-plans/README.md)               | —                                                                                      |
| 小さな AWS/Terraform のリポジトリを、規約と検査つきで始めたい                       | [kit-terraform-aws](kit-terraform-aws/README.md) | —                                                                                      |
| 既にある Terraform のリポジトリやフォルダに、検査を足したい                         | [terraform-checks](terraform-checks/README.md)   | —                                                                                      |
| 複数プランに分かれる変更の順序と経緯を追いたい                                      | [threads](threads/README.md)                     | —                                                                                      |
| 技術を学ぶためのリポジトリを作りたい                                                | [learning-template](learning-template/README.md) | —                                                                                      |
| 複数の部品が連動する仕組みを題材に学びたい                                          | [applied-quiz](applied-quiz/README.md)           | —                                                                                      |
| 外国語会話などの練習ログを添削して次の題材を出してほしい                            | [practice-review](practice-review/README.md)     | —                                                                                      |
| 調査や比較の記録を継続して集め、あとから検索したい                                  | [knowledge-vault](knowledge-vault/README.md)     | [knowledge-vault-daily-life](../starter/knowledge-vault-daily-life/STARTER.md)         |
| OSS を読んで貢献する過程のメモ、AI の回答、学びを残したい                           | [oss-notes](oss-notes/README.md)                 | —                                                                                      |
| 設計で何を採用したかと理由をあとから確認したい                                      | [decisions](decisions/README.md)                 | [decisions-web-service](../starter/decisions-web-service/STARTER.md)                   |
| アプリや CLI が利用者の目的にどこまで応えているかを記録し、次に改善する所を選びたい | [usecases](usecases/README.md)                   | —                                                                                      |
| 独り語りや対談の台本を音声化ツールへ渡したい                                        | [spoken-script](spoken-script/README.md)         | [spoken-script-personal-podcast](../starter/spoken-script-personal-podcast/STARTER.md) |
| 分かっている断片から案を並行して探索し、根拠と次の検証を整理したい                  | [idea-exploration](idea-exploration/README.md)   | —                                                                                      |

### キット系

技術が決まっているリポジトリに、規約とそれを守らせる検査を入れる。新しく始めるならキット（`kit-*`）、既にあるなら検査の部品を使う。

| テンプレート                                     | 使う場面                                                                                                                                                             | 使わない場面（→代わり）                                                                                                                                                                                                                                              |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [kit-terraform-aws](kit-terraform-aws/README.md) | （試験的）小さな AWS/Terraform のリポジトリを始めるとき。`plans` と `decisions`、pre-commit と CI の検査、新しい版の通知が一緒に入る。                               | 技術や仕様が未定なら、先に [repo-plans](repo-plans/README.md) で決める。既に Terraform の構成があるなら [terraform-checks](terraform-checks/README.md)。計画や記録の置き場だけを足すなら [plans](plans/README.md)・[decisions](decisions/README.md) を単独で入れる。 |
| [terraform-checks](terraform-checks/README.md)   | （試験的）既にある Terraform のリポジトリか、その中の 1 フォルダに検査を足すとき。今との差分を一覧で見て、1 つずつ合わせる。構成は複数でもよく、クラウドは問わない。 | 新しく始める AWS/Terraform のリポジトリなら [kit-terraform-aws](kit-terraform-aws/README.md)（この部品も一緒に入る）。                                                                                                                                               |

### 計画系

| テンプレート                       | 使う場面                                                                                                                                                                                                         | 使わない場面（→代わり）                                                                                                                    |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| [plans](plans/README.md)           | 既存コードへの機能追加を1つのプランで進めるとき。書式、ステータス、依存関係、中断・組み替え・完了報告の手順、整合性チェックを使える。                                                                            | 複数プランを束ねて予定順や手戻りを追うなら [threads](threads/README.md)、新規リポジトリの立ち上げなら [repo-plans](repo-plans/README.md)。 |
| [repo-plans](repo-plans/README.md) | 新規リポジトリを「仕様・技術選定 → 最小実装 → 土台整備」の3フェーズで立ち上げるとき。計画の書式と整合性チェックを使える。3フェーズの完了後は plans へ移り、以後の計画（目的が変わる要望を含む）は plans で扱う。 | 既存コードベースに機能を追加するなら [plans](plans/README.md)。                                                                            |
| [threads](threads/README.md)       | 複数プランにまたがる変更で、所属プラン、予定順、実装中に判明した事実、仕様変更や手戻りを追うとき。plans を内包し、プランとスレッドの双方向リンクを検査する。                                                     | 1プランで閉じる作業なら [plans](plans/README.md)、新規リポジトリの立ち上げなら [repo-plans](repo-plans/README.md)。                        |

### 学習系

| テンプレート                                     | 使う場面                                                                                                                                                                         | 使わない場面（→代わり）                                                                                                                                                                  |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [learning-template](learning-template/README.md) | 技術を学ぶリポジトリ全体を作り、学習方法をディレクトリ構造とエージェント向け指示で定めるとき。ガイド、参考パターン、移植後の検査を使える。                                       | 部品が連動する題材を使った学習なら [applied-quiz](applied-quiz/README.md)、外で行った練習ログのレビューなら [practice-review](practice-review/README.md)。                               |
| [applied-quiz](applied-quiz/README.md)           | 複数の部品が連動して意味を持つ題材を、解く・読む・組み立てる・部品を掘る、の4活動で学ぶとき。ガイド、記入例、書式の検査を使える。                                                | 単一概念を学ぶ環境など、学習リポジトリ全体を整えるなら [learning-template](learning-template/README.md)。外で行った練習ログのレビューなら [practice-review](practice-review/README.md)。 |
| [practice-review](practice-review/README.md)     | 外部の練習相手との会話ログを取り込み、未レビュー分からフィードバック・まとめ・次の題材を出すとき。セッションと出力の状態を管理し、ダッシュボードと検査・運用スクリプトを使える。 | 学習リポジトリ全体の構造なら [learning-template](learning-template/README.md)、部品が連動する題材を4活動で学ぶなら [applied-quiz](applied-quiz/README.md)。                              |

### 記録系

| テンプレート                                   | 使う場面                                                                                                                                                                                               | 使わない場面（→代わり）                                                                                                                                                                                                     |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [knowledge-vault](knowledge-vault/README.md)   | 長期にわたる調査・比較・判断の記録を、人と AI が検索して使える形で蓄積するとき。frontmatter 付き Markdown、スキーマ・検証、ダッシュボード、SQLite 全文検索、重複チェック、見送り台帳への圧縮を使える。 | リポジトリの設計判断の採否と理由を1件ずつ残すなら [decisions](decisions/README.md)。                                                                                                                                        |
| [decisions](decisions/README.md)               | リポジトリの設計判断を、何を決めたかと理由を添えて1判断＝1ファイルの ADR に残すとき。採否の状態と置き換え関係を検査できる。                                                                            | 調査・比較の過程を長期にわたって蓄積するなら [knowledge-vault](knowledge-vault/README.md)。                                                                                                                                 |
| [idea-exploration](idea-exploration/README.md) | 企画や業務改善の案を並行して掘り、派生・合流・比較を経て検証や実装計画へ渡すとき。                                                                                                                     | 判断の採否を残すなら [decisions](decisions/README.md)、長期にわたる調査記録の蓄積なら [knowledge-vault](knowledge-vault/README.md)、実行手順の計画なら [plans](plans/README.md) または [repo-plans](repo-plans/README.md)。 |
| [oss-notes](oss-notes/README.md)               | OSS を読んで学び、Issue や PR に取り組む過程を OSS ごとに残すとき。読んだ内容のメモ、確認状態つきの AI の回答、作業メモ、出典つきの学びの書式と、検査・振り返りの一覧を使える。                        | 対象を限定しない調査・比較の記録を蓄積して検索するなら [knowledge-vault](knowledge-vault/README.md)。                                                                                                                       |
| [usecases](usecases/README.md)                 | （試験的）アプリ・CLI・テンプレートなど利用者がいるものについて、利用者が達成したいことを状況ごとに分け、重要度と今の対応度を記録するとき。一覧の生成と検査、次の改善の選び方を使える。                | 選んだ改善の手順を決めるなら [plans](plans/README.md)、設計の採否と理由を残すなら [decisions](decisions/README.md)、まだ無いものの案を探るなら [idea-exploration](idea-exploration/README.md)。                             |
| [spoken-script](spoken-script/README.md)       | 独り語りや対談を Markdown の台本にして音声化するとき。雛形、任意のコレクション所属の検証、話者と発話の JSON 抽出を使える。                                                                             | 音声化やコレクション管理が不要な原稿の下書きなら、普段の文書やメモで足りる。                                                                                                                                                |

### 系統をまたぐ使い分け

- 新しいリポジトリの技術が決まっていなければ [repo-plans](repo-plans/README.md) で決め、AWS/Terraform に決まったら [kit-terraform-aws](kit-terraform-aws/README.md) を入れる。初めから決まっていればキットから始める。既に構成があるなら [terraform-checks](terraform-checks/README.md) だけを入れる。
- 設計判断の採否と理由は [decisions](decisions/README.md)、その判断を実装するための手順と作業分割は [plans](plans/README.md) に書く。
- 今あるものが利用者の目的にどこまで応えているかは [usecases](usecases/README.md) に今の状態だけを書き、そこから選んだ改善の手順は [plans](plans/README.md)、対応しないと決めた設計上の理由を詳しく残すなら [decisions](decisions/README.md) に書く。
- 練習中に組み立て方を選んだ理由は [applied-quiz](applied-quiz/README.md) の練習記録に残す。実際のリポジトリで採用・不採用にした設計の理由は [decisions](decisions/README.md) に残す。
- 複数プランをまたぐ仕様変更や手戻りの経緯は [threads](threads/README.md) に書く。恒久的な設計判断は [decisions](decisions/README.md) に記録し、スレッドから参照する。
- 特定の OSS のコードを読み、Issue や PR に取り組む過程の記録は [oss-notes](oss-notes/README.md)、技術そのものを手を動かして学ぶリポジトリの構造は [learning-template](learning-template/README.md) を使う。自分のリポジトリの実装手順は [plans](plans/README.md) に書く。
- 練習ログを添削して次の題材を出すなら [practice-review](practice-review/README.md)、調査・比較・判断を長期にわたって蓄積するなら [knowledge-vault](knowledge-vault/README.md) を使う。
- 案の探索・比較から次の検証へ渡すなら [idea-exploration](idea-exploration/README.md)、採用した設計判断の記録なら [decisions](decisions/README.md)、実装手順の計画なら [plans](plans/README.md) または [repo-plans](repo-plans/README.md) を使う。

### どれも合わないケース

- 誤字やリンク切れのような一度きりの小さな修正は、差分とコミットメッセージで意図が伝わる。
- 担当・進捗・判断の経緯を既存の Issue トラッカーで追えているチームは、その運用を続ければ足りる。
- 自分が後日読み返すだけの買い物メモなど、AI に読ませる必要のない記録は、普段のメモアプリで足りる。
- 写真や動画の素材整理など、Markdown を正本にできない対象は、素材を直接扱える管理ツールを使う。
- 数日で破棄する動作検証用リポジトリなら、検証コマンドと結果を短く残すだけで足りる。

## 使い方

1. 使いたいテンプレートを選び、そのフォルダの `README.md` を読む。
2. README の導入手順に従って導入する。[skill-tools](https://github.com/fdshg693/AI-tools/tree/main/skill-tools)（0.25.0 以降）で導入すると、入れた版が記録され、手元の変更を残したまま更新できる。無い環境では手でコピーする。
3. 整形ツールを使うリポジトリでは、下の「整形ツールの対象から外す」を行う。
4. プレースホルダやドメイン固有の記述を対象リポジトリ向けに書き換える。

### skill-tools で導入・更新する

導入先リポジトリのルートで実行する。

```bash
skill-tools templates install <name> --dry-run   # 何が置かれるかを見る
skill-tools templates install <name>
skill-tools status                               # 新しい版が出ているか、衝突が残っていないか
skill-tools templates update <name>              # 新しい版を取り込む
```

- 置かれたファイルと `skill-tools.templates.lock` を一緒にコミットする。`.skill-tools/` は端末ごとの作業状態なので `.gitignore` に入れる。
- 手元と上流の両方で変わったファイルだけが衝突になり、差分が表示される。手元の変更が要らなければ `--theirs <path>`、手で統合したか手元を残すなら `--ours <path>`、以後ずっと自分で持つなら `--local <path>` を `update` に付ける。
- 導入先固有の決まりは、`AGENTS.md` の「導入先固有の運用」節に書く。この節は更新しても変わらない。
- 手でコピー済みのフォルダも、同じ `install`（場所が既定と違えば `--to <フォルダ>`）で管理に入れられる。違うファイルが衝突として出るので、差分を確かめてから `skill-tools templates update <name> --theirs-all` でそろえる。

一緒に使うスキルを持つテンプレートでは、それも入る（skill-tools 0.30.0 以降）。`--no-deps` を付ければ入らず、無くてもテンプレートの手順は最後まで行える。

| テンプレート                                     | 一緒に入るスキル    | 使い所                                                                                                                                    |
| ------------------------------------------------ | ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| [plans](plans/README.md)                         | `review`            | 実装ステップを終える前の差分レビュー                                                                                                      |
| [threads](threads/README.md)                     | `review`            | 内包する plans と同じ                                                                                                                     |
| [oss-notes](oss-notes/README.md)                 | `learning-codebase` | 対話しながらコードを読み、理解を確かめる                                                                                                  |
| [kit-terraform-aws](kit-terraform-aws/README.md) | `review`            | 実装ステップを終える前の差分レビュー。フック `protect_generated` も登録される（[何をするか](kit-terraform-aws/README.md#自動で動くもの)） |
| [spoken-script](spoken-script/README.md)         | `azspeech-cli`      | 台本の音声化（ツール `azspeech` の導入コマンドも案内される）                                                                              |

### 手でコピーする

[キット系](#キット系)は手でのコピーに対応しない。配られたファイルが書き換えられていないかを、導入の記録と比べて検査するため。

`README.md`・`CHANGELOG.md`・`template.toml` は配らない。ほかに配らないものと置き場所は、各テンプレートの README（リポジトリのルートに置くものは導入ガイド）にある。更新は、`CHANGELOG.md` を見て自分で取り込む。

### 整形ツールの対象から外す

配られたファイルを導入先の Prettier や ruff が整形すると、手元の変更とみなされ、次に上流が変わったときに不要な衝突になる。導入したら、書き換えないファイルと `AGENTS.md` を対象から外してからコミットする。自分で書くプランや記録は外さなくてよい（[usecases](usecases/README.md) だけは、記録も外す）。plans の例:

```text
# .prettierignore
plans/AGENTS.md
plans/CLAUDE.md
plans/guides/
plans/references/
```

```toml
# pyproject.toml
[tool.ruff]
extend-exclude = ["plans/lint_plans.py", "plans/plan_lock.py"]
force-exclude = true
```

`force-exclude` は、pre-commit のようにファイル名を渡して ruff を呼ぶときに要る。無いと、渡されたファイルには除外が効かない。

導入後の運用を見たり試したりするには、[スターター一覧](../starter/README.md#一覧)を参照。
