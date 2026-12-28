## `usecases` の作業規約

利用者がいるもの（アプリ、CLI、テンプレートなど）について、利用者が達成したいこと（ユースケース）と、今どこまで応えられているかを、対象ごとに 1 ファイル（`{target}.md`）で記録する場所。機能の一覧、変化の履歴、改善の計画はここに書かない。

作業を始める前に、場面に対応するファイルを読む。

| 場面                                             | 読む場所                                                            |
| ------------------------------------------------ | ------------------------------------------------------------------- |
| 記録を書く                                       | [guides/recording.md](guides/recording.md)                          |
| 利用者から見た動作を変えたので、記録を直す       | [recording.md「直すとき」](guides/recording.md#直すとき)            |
| 次に改善する所を選ぶ、記録が今も正しいかを見直す | [guides/reviewing.md](guides/reviewing.md)                          |
| ある対象の良し悪しを知る                         | `OVERVIEW.md`（全対象の件数と改善の候補）から、対象のファイルへ進む |

## 不変条件

- 今の状態だけを書く。日付・以前の値・直した経緯・予定を残さない。理由: 書く量が増えると更新されなくなり、過去は git で見られる → [recording.md「今の状態だけを書く」](guides/recording.md#今の状態だけを書く)
- `十分` は、実際の利用か、動かした結果で確かめたときだけ付ける。理由: 文書を読んだだけで付けると、できないことを見落とす → [recording.md「根拠」](guides/recording.md#根拠)
- 重要度と対応度の正本は対象のファイル。`OVERVIEW.md` は生成物なので、手で直さない。
- 対象のファイルを直したら、リポジトリのルートで一覧を作り直し、エラー 0 で終わることを確認する（標準ライブラリのみ。`uv` が無ければ `python` でよい）。

  ```bash
  uv run usecases/lint_usecases.py usecases --write   # 一覧を作り直して検査
  uv run usecases/lint_usecases.py usecases           # 検査だけ
  ```

## サンプル

書式と粒度は、架空の会議室予約アプリの記録に合わせる。`references/` は導入先の `usecases/` と同じ構造。

| 書くもの                     | サンプル                                                 |
| ---------------------------- | -------------------------------------------------------- |
| 対象のファイル               | [references/room-booking.md](references/room-booking.md) |
| 一覧（生成されるものの見本） | [references/OVERVIEW.md](references/OVERVIEW.md)         |

## このテンプレートを編集するとき

テンプレート置き場（`core/usecases/`）で作業するときだけ従う。

- ルールの正本は `guides/`。本ファイルと `references/` にはルールを重複して書かず、リンクにする。
- プレースホルダは `{target}` のように `{}` で書く。
- 表の列、重要度・対応度・根拠の値、値ごとに要る記入を変えるときは、[recording.md](guides/recording.md) と `lint_usecases.py` の先頭の定数・`check_row` を同時に更新する。候補の並び順は [reviewing.md](guides/reviewing.md) と `CANDIDATES` が対になる。
- 変更したら、テンプレート置き場のルートで次を実行する。同じ置き場の `usecases/`（テンプレート集自身の記録）も検査する。

  ```bash
  uv run core/usecases/lint_usecases.py --examples core/usecases/references --write
  uv run core/usecases/lint_usecases.py usecases --write
  uv run python -m unittest discover -s core/tests
  ```

## 導入先固有の運用

対象の分け方、利用の様子を確かめられる場所（問い合わせ、ログなど）、改善の計画を書く場所など、導入先固有の運用はこの節に書き足す。
