---
status: unverified
asked: 2026-03-05
answered_by: Claude
---

# `iter_rows` はファイル全体をメモリに読むか

## 質問

`tinycsv.iter_rows` に数 GB のファイルを渡すと、全体をメモリに読み込むか。

## 回答

1行ずつ読むジェネレータなので、メモリ使用量は最長の行の長さで決まる。

## 確認

未確認。`tinycsv/reader.py` の `iter_rows` を読み、大きなファイルで `tracemalloc` の値を測れば確かめられる。いまの作業には関係しないため後回しにしている。
