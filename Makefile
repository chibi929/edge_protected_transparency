.DEFAULT_GOAL := help

# デフォルト値
output_dir ?= output

setup:
	@echo "🚀 セットアップ開始..."
	@uv sync
	@echo "✅ セットアップ完了"

run:
	@uv run python main.py --directories $(directories) --output $(output_dir)

lint:
	@echo "🔍 Lintチェック中..."
	@uv run ruff check .

format:
	@echo "✨ フォーマット中..."
	@uv run ruff format .

lint-fix:
	@echo "🔧 Lint修正 + フォーマット中..."
	@uv run ruff check --fix .

help:
	@echo "Usage:"
	@echo "    make setup"
	@echo "    make run directories='dir1 dir2' [output_dir='output']"
	@echo "    make lint"
	@echo "    make format"
	@echo "    make lint-fix"
