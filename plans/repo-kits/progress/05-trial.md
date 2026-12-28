# 既存のフォルダでの試用

2026-12-28、macOS（arm64）。skill-tools 0.36.1、Terraform 1.17.3、just 1.59.0、lefthook 2.1.9。違反と残り 4 フォルダは使い捨ての clone で試した。

## `skill-tools-telemetry` の差分

| 差分                        | 件数 | 扱い                                                                                                      |
| --------------------------- | ---- | --------------------------------------------------------------------------------------------------------- |
| `.gitignore` の行           | 9    | 足した。`terraform/` だけに効く同じ種類の行は、新しい行で足りるので置き換えた                             |
| `justfile` の読み込みと検査 | 3    | `import`・`check`・`check-local` を足した。`check-local` は今の `test` を呼ぶ。既存のレシピとの衝突は無い |
| pre-commit と CI            | 4    | `guides/adopt.md` の例をそのまま写した                                                                    |

## 違反

| 変更                           | pre-commit | CI が呼ぶ `check.py` |
| ------------------------------ | ---------- | -------------------- |
| `terraform/main.tf` の整形崩れ | 落ちる     | —                    |
| `terraform/tfplan` の追跡      | 落ちる     | —                    |
| `lefthook.yml` のジョブを外す  | 通る       | 落ちる               |
| ワークフローを消す             | 通る       | 落ちる               |
| `agent-mailbox/` だけの変更    | 飛ばされる | —                    |

アンブレラの無い clone でも、このリポジトリのジョブだけが動いた。

## 更新

- 1.0.0 → 1.0.1: `check.py` と `rules.md` だけが置き換わり、`kit-gaps` は 0 件のまま。
- 使い捨ての上流で、秘密の対象に `*.p12` を足した 2.0.0 を作った。`--major` を付けるまで `held`。取り込むと `.gitignore` の不足で落ち、行を足すと通る。
- `.kit/rules.md` を手で変えてから更新すると `conflict`（終了コード 4）。検査も落ち、`--theirs` で戻る。

## `agent-log-archive` の lock

`h1:` が 1 つしか無い。`init -lockfile=readonly` は通るが、`validate` が `does not match any of the checksums recorded in the dependency lock file` で落ちる。provider のキャッシュを使わなくても同じ。`kit-lock` で `h1:` が 2 つ増え、版は変わらず、通るようになった。

## GitHub Actions（`infra`）

| ブランチ                                   | 結果 | 実行                                                                       |
| ------------------------------------------ | ---- | -------------------------------------------------------------------------- |
| `mac`（`a006052`）                         | 成功 | [30 秒](https://github.com/fdshg693/AI-infra/actions/runs/52148386225)     |
| 使い捨て（`main.tf` の整形崩れ。削除済み） | 失敗 | [`kit-fmt`](https://github.com/fdshg693/AI-infra/actions/runs/52148387857) |
