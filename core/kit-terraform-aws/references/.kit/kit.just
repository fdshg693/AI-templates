# キットが持つ検査と準備。直接直さない（.kit/rules.md）。
# このリポジトリだけの検査は、ルートの justfile の check-local に足す。

kit_python := "uv run --no-project --python 3.13"

# キットの検査をすべて行う。pre-commit と CI もこれを直接呼ぶ
kit-check: kit-rules kit-fmt kit-validate kit-plans kit-decisions

# 秘密のファイル、.gitignore、provider の lock、キットのファイルと読み込み
kit-rules:
    {{ kit_python }} .kit/check.py

kit-fmt:
    terraform fmt -check -diff -recursive

# AWS の認証は要らない。provider の取得にネットワークが要る
kit-validate:
    terraform init -backend=false -input=false -lockfile=readonly
    terraform validate

kit-plans:
    {{ kit_python }} plans/lint_plans.py plans

kit-decisions:
    {{ kit_python }} decisions/lint_decisions.py decisions

# provider の lock を手元の macOS と CI の Linux の両方で使える形で作り、pre-commit を入れる
kit-setup:
    terraform init -backend=false -input=false
    terraform providers lock -platform=linux_amd64 -platform=darwin_arm64
    lefthook install
