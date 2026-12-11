---
status: verified
asked: 2026-03-02
answered_by: Claude
---

# フィールド内の引用符はどうエスケープされるか

## 質問

tinycsv でフィールドに `"` が含まれるとき、書き込みではどうエスケープされるか。読み込みは同じ規則で戻せるか。

## 回答

書き込みでは `"` を `""` に重ね、フィールド全体を `"` で囲む。読み込みも同じ規則で戻す。`escapechar` を指定するとバックスラッシュ方式に切り替えられる。

## 確認

- 方法: コード読解と実行（コミット `4f2a9c1`、版 2.3.0）
- 結果: 主旨は一致した。`Writer._escape` が `"` を `""` に置き換える（`tinycsv/writer.py:61`）。`dumps([['a"b']])` は `"a""b"` を返し、`loads` で元に戻った。
- 残り: `escapechar` は `Writer.__init__` の引数に見当たらない（`tinycsv/writer.py:20-31`）。過去の版にあったかは確かめていない。[#157](../work/157-docs-quote-example.md) の作業で CHANGELOG を見る。
