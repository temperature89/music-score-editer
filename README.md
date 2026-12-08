# music-score-editor

PDF楽譜の分割・結合・ページ編集と、楽譜ファイルの整理を行うコマンドラインツールです。コマンドは `msc` で実行します。

## インストール

Pythonの仮想環境を使う場合:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -e .
```

インストール済みのバージョンを更新する場合は、リポジトリのルートで実行します。

```bash
python -m pip install -e .
```

インストールを確認します。

```bash
msc --help
```

`--help` の使い方・引数・オプションの説明は日本語で表示されます。ヘルプは各コマンドでも確認できます（例: `msc pdf rotate --help`）。

## プロジェクト構成

Pythonの標準的な `src` レイアウトを採用しています。

```text
.
├── pyproject.toml
├── README.md
├── src/
│   └── music_score_editor/
│       ├── __main__.py
│       ├── cli.py
│       ├── file/
│       └── pdf/
└── tests/
```

アプリケーション本体は `src/music_score_editor/`、自動テストは `tests/` に配置します。`pyproject.toml` がパッケージ、CLIエントリーポイント、テスト設定を管理します。

## 開発

開発用依存関係を含めてインストールし、テストを実行します。

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

CLIはインストール後に `msc` で実行できます。Pythonモジュールとして起動する場合は次のとおりです。

```bash
python -m music_score_editor --help
```

## コマンド

### PDF操作

#### 分割

PDFを指定したページ数ごとに分割します。出力先はカレントディレクトリの `outputs/` です。

```bash
msc pdf split 楽譜.pdf --n 2
```

#### 結合

複数のPDFを引数の順に結合します。

```bash
msc pdf merge 前半.pdf 後半.pdf
```

#### A3・A4変換

`a3` はA4ページを左右に並べてA3にし、`a4` はA3ページを左右に分けてA4にします。出力先を省略すると入力ファイル名をもとに自動設定されます。

```bash
msc pdf convert-size 楽譜.pdf a3 -o 楽譜_A3.pdf
msc pdf convert-size 楽譜_A3.pdf a4 -o 分割/
```

#### ページ抽出・削除

抽出するページ範囲の開始・終了ページと、削除するページ番号は1始まりです。削除ページは複数指定できます。

```bash
msc pdf extract 楽譜.pdf 1 10 -o 抜粋.pdf
msc pdf remove 楽譜.pdf 2 5 7 -o ページ削除済み.pdf
```

#### 回転

全ページを90度、180度、または270度回転します。

```bash
msc pdf rotate 楽譜.pdf 90 -o 回転済み.pdf
```

#### ページの入れ替え

1始まりのページ番号を2つずつ組にして交換します。入力にフォルダを指定すると、その直下にあるPDFに適用します。

```bash
# 1ページ目と3ページ目を交換
msc pdf swap 楽譜.pdf 1 3 -o 入れ替え済み.pdf

# 1と3、2と4を交換
msc pdf swap 楽譜.pdf 1 3 2 4 -o 入れ替え済み.pdf

# フォルダ内のPDFに適用し、出力先フォルダへ保存
msc pdf swap scores 1 3 -o swapped
```

#### 用紙サイズに合わせる

PDFを指定した用紙サイズに合わせます。入力にフォルダを指定すると、その直下にあるPDFを処理します。

```bash
msc pdf fix-size 楽譜.pdf A4 -o output.pdf
msc pdf fix-size scores A3 -o fixed/
```

#### 冊子用の面付け・分割

`impose` はA4のページをA3両面・中綴じ用に面付けします。ページ数が4の倍数でない場合、空白ページを追加します。`split` は面付けされたPDFを通常のA4ページ順に戻します。

```bash
msc pdf booklet impose 楽譜.pdf -o 冊子印刷用.pdf
msc pdf booklet split 冊子印刷用.pdf -o ページ順.pdf
```

### ファイル整理

#### 楽器フォルダへの振り分け

入力フォルダからPDFを再帰的に探し、指定した各出力先へ振り分けてコピーします。

```bash
msc files distribute scores 配布先1 配布先2
```

#### PDFの収集

入力フォルダからPDFを集めます。出力先を省略すると `outputs/` が使われます。

```bash
msc files collect 定期演奏会 -o outputs
```

#### PDFの連番リネーム

指定したフォルダ内のPDFを `<名前>_<連番>.pdf` の形式に変更します。

```bash
msc files rename scores 楽譜
```

### フォルダ作成

楽譜用の標準的なフォルダ構成を作成します。必要に応じて、各楽器フォルダの中に作るサブフォルダを指定できます。

```bash
msc folders create --name "定期演奏会" --subdir "1st" --subdir "2nd"
```

## オプションについて

PDFの出力先は `-o` または `--output` で指定できます。従来のコマンドとの互換性のため、一部のコマンドでは `--destination` や `--name` も利用できます。詳細は各コマンドの `--help` を参照してください。

以前のフラットなコマンド名（例: `msc split`、`msc rotate`）も互換性のため残しています。新しい使い方は `pdf`、`files`、`folders` のグループコマンドを利用してください。
