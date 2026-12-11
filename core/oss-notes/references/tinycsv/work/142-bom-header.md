---
status: merged
issue: https://example.com/tinycsv/tinycsv/issues/142
pr: https://example.com/tinycsv/tinycsv/pull/149
started: 2026-03-03
---

# #142 BOM 付きファイルで最初の列名が壊れる

## 目的

Excel が出力した BOM 付きの CSV を読むと、最初の列名の先頭に `﻿` が付く。原因を特定して直す。

## 結果

`tinycsv.open` に `strip_bom=True`（既定）を足す PR がマージされた。既定の `encoding` を `utf-8-sig` に変える最初の案は、書き込み時にも BOM が付くという理由でメンテナに断られ、読み込み時だけ取り除く方式に変えた。

## 関連

- [BOM 付きファイルの先頭はどう読まれるか](../qa/2026-03-03-bom-handling.md)

## ログ

### 2026-03-03

- Issue の手順で再現した。`rows[0]` のキーが `"﻿id"` になる（2.3.0）。
- AI の回答は「自動で取り除かれる」だったが、`tinycsv/io.py:15` の既定値は `"utf-8"` だった。
- `CONTRIBUTING.md` を読んだ。テストは `pytest`、変更には `CHANGELOG.md` の追記が要る。

### 2026-03-04

- 既定の `encoding` を `utf-8-sig` に変える PR（#149）を出した。
- メンテナのコメント: 同じ `encoding` が書き込みにも使われるので、出力に BOM が付いてしまう。

### 2026-03-06

- 読み込み時だけ先頭の BOM を取り除く `strip_bom` に作り直した。テストを2件足した。
- マージされた。
