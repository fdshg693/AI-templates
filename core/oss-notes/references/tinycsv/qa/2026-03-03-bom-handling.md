---
status: wrong
asked: 2026-03-03
answered_by: Claude
---

# BOM 付きファイルの先頭はどう読まれるか

## 質問

UTF-8 の BOM が付いた CSV を `tinycsv.open` で読むと、BOM はどう扱われるか。

## 回答

`tinycsv.open` は既定で `utf-8-sig` を使うので、BOM は自動で取り除かれる。

## 確認

- 方法: コード読解と実行（コミット `4f2a9c1`、版 2.3.0）
- 結果: 食い違った。既定の `encoding` は `"utf-8"` で（`tinycsv/io.py:15`）、BOM は取り除かれない。BOM 付きのファイルを読むと、最初の列名が `"﻿id"` になった。
- 正しい内容: BOM を取り除くには `encoding="utf-8-sig"` を明示する。既定値の変更は [#142](../work/142-bom-header.md) で提案した。
