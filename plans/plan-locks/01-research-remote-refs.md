---
type: Plan Step
---

# Step 1: リモートの ref がロックに使えるかを確かめる（調査）

## やること

ローカルでは確認済みの条件付き push が、GitHub 本体と各端末の環境でも同じように動くかを確かめる。結果で、Step 2 以降の進め方を決める。

## 調査観点

- GitHub が `refs/plan-locks/` への作成・条件付き更新・削除を受け付けるか。拒否されたときの出力と終了コード
- この ref への push で、GitHub Actions が動いたり、画面に通知が出たりしないか。ブランチ保護・ルールセットの影響を受けないか
- `claude-cloud` から、作業ブランチ以外の ref へ push できるか。`ls-remote` で読めるか
- 普通の `git fetch`・`git clone` で、この ref が取得されないこと（作業の邪魔にならないこと）
- `git push` の応答が失われたとき、`ls-remote` の読み直しで自分が取れたかを判定できるか
- Windows・WSL で、認証のプロンプトで止まらずに失敗させる方法（`GIT_TERMINAL_PROMPT=0` など）

## 調査結果

2026-12-28 に、WSL（git 2.43.0）の 2 つの clone から `fdshg693/AI-templates` へ試験用の ref を push して確かめた。ref は最後に消した。**方式は変えずに Step 2 へ進める。**

- **作成・更新・削除**: 条件付き push はすべて受け付けられた。古い値を条件にした更新・削除と、2 人目の作成は拒否された（終了コード 1）。
- **同時の push**: 作成と更新を 3 回ずつ競わせ、毎回片方だけが成功した。負けた側の表示は、push 前に分かれば `[rejected] (stale info)`、同時なら `[remote rejected] (cannot lock ref ...)` と 2 通りある。
- **同じ commit の再 push**: `[up to date]`・終了コード 0 になる。応答を失った後のやり直しは安全だが、別の人の commit が偶然同じ hash だと両方が成功と判定する。
- **読み直し**: `ls-remote` で今の hash が分かり、自分の commit と比べて判定できる。
- **普通の fetch・clone**: ref も commit も取得されない。明示した fetch では読める。
- **Actions・通知**: リポジトリの events・activity に push は出なかった。AI-templates にはワークフローが無く、Actions の実測はしていない。アンブレラの push のワークフローはすべて `branches: main` だけで、[公式の説明](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)から動かないと見込む。ルールセットもアンブレラの 1 つだけで、対象はブランチ。
- **認証**: `GIT_TERMINAL_PROMPT=0` で、認証情報が無いときは止まらず終了コード 128 で失敗した。Windows は未確認で、Step 4 で確かめる。
- **オフライン**: 名前解決の失敗はすぐ 128 で終わるが、応答しない接続先では 20 秒・30 秒の打ち切りまで戻らなかった。
- **`claude-cloud`**: [公式の説明](https://code.claude.com/docs/en/cloud-environments#github-proxy)では、プロキシがブランチ以外への push とブランチの削除を拒否する。ロックの着手・解放・引き取り・削除はできない。実機では確かめておらず、`ls-remote` で一覧を読めるかも不明。

## 計画との差分

- `claude-cloud` の実機確認はやめた。ロックは使えない前提にし、制限の明記とほかの機能への影響が無いことを Step 2・3 に足した（ユーザー決定）。

## 作業単位

- [x] GitHub での確認（試験用の ref を作り、最後に消す）
- [x] `claude-cloud` の制限を公式ドキュメントで確認
- [x] 結果をまとめ、Step 2〜4 に反映する

## 進め方

- **実行主体**: メインエージェント。公式ドキュメントは `web-lookup` スキルで調べる。
- GitHub への push を伴うので、実行前にユーザーの了承を得る。
- GitHub 自体で使えないときは、方式を選び直す。
