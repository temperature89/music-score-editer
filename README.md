# music-score-editor

PDF楽譜を編集するためのCLIツールです。

## インストール

```bash
pip install -e .
```

## 前提ライブラリ

```bash
pip install pypdf PyPDF2 pypdfium2 pillow pytesseract
```

スキャン譜の楽器名推定（`msc files label`）には、別途 Tesseract OCR が必要です。

```bash
brew install tesseract tesseract-lang
```

## コマンド一覧

新しいコマンドは `pdf`、`files`、`folders` のグループに分かれています。
以前のフラットなコマンド名も後方互換性のため引き続き利用できます。
出力先は共通の短縮形 `-o` で指定できます（例: `-o output.pdf`）。
従来の `--destination` や `--name` も引き続き利用できます。

### `pdf split`

PDFを指定したページ数ごとに分割し、`outputs/` に保存します。

```bash
msc pdf split <file> --n <1つの出力PDFに含めるページ数>
```

**例:**
```bash
msc pdf split input.pdf --n 2
```

### `pdf merge`

複数のPDFファイルを1つのPDFに結合します。

```bash
msc pdf merge <file1> <file2> ...
```

**例:**
```bash
msc pdf merge file1.pdf file2.pdf file3.pdf
```

### `folders create`

楽譜用のフォルダ構造を作成します。

```bash
msc folders create --name <ディレクトリ名> --subdir <最下層のディレクトリ名>
```

**例:**
```bash
msc folders create --name "定期演奏会" --subdir "01_Picc" "02_Cl" "03_Sax"
```

### `files distribute`

ディレクトリ内のPDFを複数の出力先にコピーします。

```bash
msc files distribute <source_directory> <destination1> <destination2> ...
```

**例:**
```bash
msc files distribute scores dir1 dir2 dir3
```

### `files collect`

指定フォルダ内のPDFを収集して1つのフォルダにまとめます。

```bash
msc files collect <source> -o <出力先>
```

**例:**
```bash
msc files collect 定期演奏会 -o outputs
```

### `files rename`

指定ディレクトリ内のPDFを `<filename>_<通し番号>.pdf` にリネームします。

```bash
msc files rename <directory> <filename>
```

### `pdf convert-size`

PDFをA3またはA4に変換します。

```bash
msc pdf convert-size <source> <a3|a4> -o <出力先>
```

**例:**
```bash
# A4 PDFをA3サイズに結合
msc pdf convert-size input.pdf a3 -o output.pdf

# A3 PDFをA4サイズに分割
msc pdf convert-size input.pdf a4 -o output.pdf
```

### `pdf extract`

PDFから指定した範囲のページを抽出します。

```bash
msc pdf extract <input_pdf> <start_page> <end_page> -o <出力先>
```

**例:**
```bash
msc pdf extract input.pdf 1 10 -o extracted.pdf
```

### `pdf remove`

PDFから指定したページを削除します。

```bash
msc pdf remove <input_pdf> <pages_to_remove>... -o <出力先>
```

**例:**
```bash
msc pdf remove input.pdf 1 3 5 -o output.pdf
```

### `pdf booklet impose` / `pdf booklet split`

冊子用の面付けと、面付け済みPDFの分割を行います。

```bash
msc pdf booklet impose <source> [-o <出力先>]
msc pdf booklet split <source> [-o <出力先>]
```

### `pdf fix-size`

PDFのページを指定した用紙サイズに合わせます。

```bash
msc pdf fix-size <source> <paper_size> [-o <出力先>]
```

### `pdf rotate`

PDFを指定した角度で回転します。

```bash
msc pdf rotate <source> <angle> [-o <出力先>]
```

### `pdf swap`

指定したページ同士を入れ替えます。ページ番号は1始まりで、2つずつ組にして順に交換します。
ディレクトリを指定した場合は、その直下のPDFすべてに同じ入れ替えを適用します。

```bash
msc pdf swap <source> <page_a> <page_b> [<page_c> <page_d> ...] -o <出力先>
```

**例:**
```bash
# 1ページ目と3ページ目を入れ替える
msc pdf swap input.pdf 1 3 -o output.pdf

# 1↔3 のあと 2↔4 を入れ替える
msc pdf swap input.pdf 1 3 2 4

# ディレクトリ内の全PDFに同じ入れ替えを適用する
msc pdf swap scores 2 3 -o swapped
```

### `files label`

スキャン譜の1ページ目ヘッダーをOCRし、`<曲名>_<楽器略称>.pdf` にリネームします。
略称は `files distribute` と同じ体系です（`Fl`, `Tp`, `Cl`, `ASax` など）。曲名に `_` は使いません。

```bash
msc files label <source> --title <曲名> -o <出力先> --dry-run
```

**例:**
```bash
# 推定結果だけ確認する
msc files label scores --title 星条旗 --dry-run

# 同じ曲のパート譜を 星条旗_Fl.pdf などにリネームする
msc files label scores --title 星条旗
```
