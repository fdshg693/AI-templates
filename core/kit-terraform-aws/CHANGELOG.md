# Changelog

## 2.0.0 - 2026-12-28

### Changed

- 検査（`.kit/`）を部品 [terraform-checks](../terraform-checks/README.md) に分けた。一緒に導入され、版は別に上がる。
- 構成をルートに限らず、すべて検査する。どの構成からも読み込まれないモジュールは、provider の lock が無いことで落ちる。
- `.gitignore` は、行の有無でなく、実際に無視されるかで判定する。
- `terraform fmt` に、追跡しているファイルだけを渡す。
- provider の lock を Windows の分も作る。

### Fixed

- S3 の backend を初期化した端末で、検査が AWS の認証を求めて落ちることがあった。

### 導入先の作業

- 1.0.0 を導入したリポジトリは無いので、自動の移行は用意していない。1.0.0 を試していたら、`skill-tools templates remove kit-terraform-aws` の後に入れ直す。
- 読み込まれていないモジュールで落ちたら、どれかの構成から読み込むか、消す。

## 1.0.0 - 2026-12-27

### Added

- 初版（試験的）。7 つの規約の検査、pre-commit と CI、新しい版の通知、`plans` と `decisions` の同時導入。
