# idea-exploration

分かっている断片から問いを作り、複数案とその根拠を記録しながら探索するテンプレート。アプリやサービスの企画だけでなく、業務改善などのテーマにも使える。

- **対象**: AGENTS.md / CLAUDE.md を読むエージェントと一緒に、案を並行して検討したい人。
- **含まれるもの**: エージェント向けのルール、場面別ガイド、記入例、テーマ内の必須見出しと相対リンクを検査するスクリプト。

他のテンプレートとの使い分けは[選び方ガイド](../README.md#一覧)を参照。

## 前提と限界

- Markdown の記録を正本にし、観察・推測・未確認を区別して人とエージェントが探索を続ける。
- lint はテーマの入口に `## 問い` があることと、テーマ内の相対リンクが解決することを確認する。案の妥当性や比較結果は評価しない。
- 状態値、frontmatter、タグ、候補数を固定しない。必要な記録はテーマに合わせて追加する。

## 導入手順

導入先リポジトリのルートに `idea-exploration/` を作り、次をコピーする。README とテストはテンプレート集での説明・保守用なので、導入先にはコピーしない。

| コピー元（`core/idea-exploration/` 内） | コピー先                                    | 用途                                          |
| --------------------------------------- | ------------------------------------------- | --------------------------------------------- |
| `AGENTS.md`                             | `idea-exploration/AGENTS.md`                | エージェント向けの入口と不変条件              |
| `CLAUDE.md`                             | `idea-exploration/CLAUDE.md`                | Claude Code から `AGENTS.md` を読むための参照 |
| `guides/`                               | `idea-exploration/guides/`                  | 探索・記録・比較・引き継ぎの手順              |
| `references/`                           | `idea-exploration/references/`              | ガイドから参照する記入例                      |
| `lint_idea_exploration.py`              | `idea-exploration/lint_idea_exploration.py` | 導入先の記録を検査するスクリプト              |

テンプレート集のリポジトリルートからコピーする場合の例:

```bash
SOURCE=core/idea-exploration
DEST=/path/to/target-repository/idea-exploration
mkdir -p "$DEST/ideas"
cp "$SOURCE/AGENTS.md" "$SOURCE/CLAUDE.md" "$SOURCE/lint_idea_exploration.py" "$DEST/"
cp -R "$SOURCE/guides" "$SOURCE/references" "$DEST/"
```

`/path/to/target-repository` は導入先の実際のパスに置き換える。すでに導入先に `idea-exploration/` がある場合は、既存ファイルを確認してから必要なものを追加する。

記入例は必須ではない。実例を探索記録として使う場合だけ、必要に応じて次のように `references/ideas/food-waste/` を `ideas/` にコピーする。数値や判断条件は説明用の仮置きなので、実際の観察結果と混同しない。

```bash
SOURCE=core/idea-exploration
DEST=/path/to/target-repository/idea-exploration
cp -R "$SOURCE/references/ideas/food-waste" "$DEST/ideas/"
```

### ルールの参照を追加する

導入先ルートの `AGENTS.md` に、既存の指示を置き換えず次の内容を追記する。

> アイデア探索の記録を作成・更新するときは `idea-exploration/AGENTS.md` に従う。

Claude Code を使う場合は、ルートの `CLAUDE.md` から `@idea-exploration/AGENTS.md` を参照する方法でもよい。ルートの指示ファイルがまだなければ作成する。

### 最初の探索と検査

1. [断片から探索を始める](guides/start.md)を読み、`idea-exploration/ideas/<theme>/README.md` を作る。`<theme>` は内容を表す短いケバブケースにし、`## 問い` を書く。分からない項目を埋める必要はない。
2. 導入先リポジトリのルートで、作成したテーマを検査する。

   ```bash
   uv run idea-exploration/lint_idea_exploration.py idea-exploration/ideas
   ```

3. 記入例も検査する場合は、次を実行する。

   ```bash
   uv run idea-exploration/lint_idea_exploration.py --examples idea-exploration/references
   ```

エラーは `path:line: message` 形式で表示され、検査に失敗すると終了コードは 0 以外になる。検査できる内容と限界は [案と共有メモを記録する](guides/notes.md#構造の-lint)を参照。

`{name}` 形式で置き換える必須プレースホルダはない。ガイド中の `<theme>` は説明用の記号なので、実際のテーマ名でフォルダやファイルを作る。

## テンプレートの保守

テンプレート集のルートで、記入例と lint のテストを検査する。

```bash
uv run core/check_readmes.py
uv run python -m unittest discover -s core/idea-exploration/tests
uv run core/idea-exploration/lint_idea_exploration.py --examples core/idea-exploration/references
```
