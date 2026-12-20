# tinycsv

CSV の読み書きを行う小さな Python ライブラリ（記入例のための架空の OSS）。

- リポジトリ: https://example.com/tinycsv/tinycsv
- 手元の clone: `~/src/tinycsv`（参照コミット `4f2a9c1`）
- 手元に入っている版: 2.3.0
- 最終振り返り: 2026-03-08

## いまの作業

- [#157 引用符の例をドキュメントに足す](work/157-docs-quote-example.md) — 次は `docs/quoting.md` に入れる例を3つ書き、doctest を通す。

## 索引

### メモ

- [引用符の処理](notes/quoting.md)

### 質問と回答

- [フィールド内の引用符はどうエスケープされるか](qa/2026-03-02-quote-escape.md)
- [BOM 付きファイルの先頭はどう読まれるか](qa/2026-03-03-bom-handling.md)
- [`iter_rows` はファイル全体をメモリに読むか](qa/2026-03-05-streaming-memory.md)

### 作業

- [#142 BOM 付きファイルで最初の列名が壊れる](work/142-bom-header.md)
- [#157 引用符の例をドキュメントに足す](work/157-docs-quote-example.md)

### 学び

- [learnings.md](learnings.md)
