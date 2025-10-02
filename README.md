# edge-protected-transparency

エッジ検出を使ってキャラクター領域を保護しながら背景を透過処理する Python スクリプト

## 概要

このツールは、PNG 画像の背景を自動的に透過処理します。Canny エッジ検出アルゴリズムを使用してキャラクター領域を識別し、その部分を保護しながら背景のみを透過します。

### 主な機能

- **エッジ検出によるキャラクター保護**: Canny エッジ検出でキャラクター領域を自動識別
- **背景の自動検出**: HSV 色空間を使った白背景の検出
- **複数ディレクトリの一括処理**: 複数のディレクトリを一度に処理可能
- **詳細な処理レポート**: ディレクトリごとの成功率や処理結果を表示

## 必要要件

- Python 3.12 以上
- uv

## セットアップ

```bash
make setup
```

## 使い方

### 基本的な使い方

```bash
make run directories='dir1 dir2' output_dir='output'
```

### パラメータ

- `directories`: 処理対象のディレクトリ（複数指定可能、スペース区切り）
- `output_dir`: 出力先ディレクトリ（省略時は`output`）

### 使用例

```bash
# 単一ディレクトリの処理
make run directories='images'

# 複数ディレクトリの処理
make run directories='dir1 dir2 dir3'

# 出力先を指定
make run directories='images' output_dir='transparent_images'
```

### 直接実行する場合

```bash
uv run python main.py --directories dir1 dir2 --output output
```
