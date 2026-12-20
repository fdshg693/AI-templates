---
status: working
issue: https://example.com/tinycsv/tinycsv/issues/157
started: 2026-03-07
---

# #157 引用符の例をドキュメントに足す

## 目的

ドキュメントに、引用符を含むフィールドの読み書きの例がない。Issue で例の追加が求められているので、`docs/quoting.md` を足す。

## 現状と次にやること

- 現状: 書き込みと読み込みの規則は[メモ](../notes/quoting.md)にまとめた。メンテナから「例は doctest で検証できる形に」と指定された。
- 次: `docs/quoting.md` に例を3つ（引用符を含む、改行を含む、`quote_all`）書き、`pytest --doctest-glob="docs/*.md"` を通す。
- その次: CHANGELOG で `escapechar` が過去にあったかを確かめ、あればドキュメントに「削除済み」と書くかをメンテナに聞く。

## 関連

- [引用符の処理](../notes/quoting.md)
- [フィールド内の引用符はどうエスケープされるか](../qa/2026-03-02-quote-escape.md)

## ログ

### 2026-03-07

- Issue に着手するとコメントした。メンテナの返信: 例は doctest で検証できる形にしてほしい。
- `docs/` の既存ページは `pytest --doctest-glob` で検証されている（`pyproject.toml` の `[tool.pytest.ini_options]`）。
