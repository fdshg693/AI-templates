# Changelog

## 1.0.1 - 2026-12-28

### Changed

- `.env.*` の行を足すよう知らせるとき、`.env.example` を残す `!*.example` も案内する。
- 別の OS だけで作った provider の lock で `validate` が落ちたとき、直し方（`just kit-lock`）を表示する。

## 1.0.0 - 2026-12-28

### Added

- 初版（試験的）。`kit-terraform-aws` 1.0.0 の検査を部品に切り出した。
- リポジトリの中の 1 フォルダと、複数の構成に対応した。
- 今との差分を規約ごとに出す `kit-gaps`。
