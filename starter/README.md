# スターター置き場

`core/` のテンプレートを架空のリポジトリに導入し、**しばらく運用した状態**を再現した一式を置く。core の `references/` が「書式が一意に分かる最小の記入例」なのに対し、スターターは成果物が積み重なったときに出てくる状況（状態の遷移途中、成果物どうしの参照、導入先固有の運用の書き足し）を見せる。

- そのままテンプレート集の外へコピーし、エージェントにテンプレートの運用を試させる起点にする。
- 1つのテンプレートに複数のスターターがあってよい（題材ごとに作る）。

## 一覧

| スターター                                                                  | 元のテンプレート                                | 題材                                                                                                               |
| --------------------------------------------------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| [decisions-web-service](decisions-web-service/STARTER.md)                   | [core/decisions](../core/decisions)             | タスクボード Web サービスの API で、設計判断8件（置き換えの連鎖・複数判断の一括置き換え・不採用・提案中を含む）    |
| [knowledge-vault-daily-life](knowledge-vault-daily-life/STARTER.md)         | [core/knowledge-vault](../core/knowledge-vault) | 架空の人物の日常生活の記録を約1年分（近況・古い記録の要約・やめたことの台帳・profile への昇格・area での絞り込み） |
| [spoken-script-personal-podcast](spoken-script-personal-podcast/STARTER.md) | [core/spoken-script](../core/spoken-script)     | 就寝前の個人用ポッドキャスト。自然の独り語りと暮らしの文化を語る対話をシリーズ別に蓄積し、音声化に渡す             |

## 構成

```text
starter/<template>-<題材>/      # 例: decisions-web-service
├── STARTER.md                  # スターターの説明。frontmatter に検査用の宣言（下記）
├── README.md / AGENTS.md / CLAUDE.md   # 架空リポジトリのルート。テンプレートへの1行の導線を含む
└── <installed_at>/             # core/<template>/ を README.md 以外コピーし、成果物を足したもの
```

テンプレートが「`references/` の中身をリポジトリのルートにコピーし、決まった箇所を書き換える」形（knowledge-vault など）なら、`source: references`・`installed_at: .` にし、書き換えるファイルを `adapted`、置き換えるサンプルデータを `samples` に挙げる。

`STARTER.md` の frontmatter:

```yaml
---
template: decisions # core/ 直下のフォルダ名
installed_at: decisions # スターター内のコピー先
extended: [AGENTS.md] # 追記だけを許すコピー（「導入先固有の運用」節など）
lint: decisions/lint_decisions.py decisions # スターターのルートから実行する lint と引数
---
```

| キー           | 必須 | 意味                                                                                                                               |
| -------------- | ---- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `template`     | ✓    | `core/` 直下のフォルダ名                                                                                                           |
| `source`       |      | コピー元を `core/<template>/<source>/` に絞る（省略時はテンプレート全体）                                                          |
| `installed_at` | ✓    | スターター内のコピー先（ルートなら `.`）                                                                                           |
| `extended`     | ✓    | 追記だけを許すコピー（無ければ `[]`）                                                                                              |
| `adapted`      |      | テンプレートの導入手順が書き換えを求めるファイル（存在だけ検査）                                                                   |
| `samples`      |      | テンプレートのサンプルデータで、スターターの成果物に置き換えるもの（検査しない。`*` は `/` をまたぐ）                              |
| `lint`         | ✓    | スターターのルートから実行する検査。`[a, b]` で複数。`uv` で始まるものはそのまま実行し、それ以外は Python スクリプトとして実行する |

スターターの作成・編集と同期の手順は [AGENTS.md](AGENTS.md) を参照。
