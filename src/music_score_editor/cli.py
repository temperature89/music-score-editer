import typer
import typer.rich_utils as rich_utils
from typer.core import TyperCommand, TyperGroup
from pathlib import Path
from typing import Optional
from music_score_editor.pdf.split import split_by_n
from music_score_editor.file.make_dir import make_dir
from music_score_editor.pdf.merge import merge_pdfs
from music_score_editor.file.distribute import distribute_file
from music_score_editor.file.collect import collect_pdfs
from music_score_editor.file.rename import rename_pdfs
from music_score_editor.pdf.split_a3_to_a4 import split_a3_to_a4
from music_score_editor.pdf.combine_a4_to_a3 import combine_a4_to_a3
from music_score_editor.pdf.extract import extract_pages
from music_score_editor.pdf.remove import remove_pages
from music_score_editor.pdf.make_booklet import impose_booklet
from music_score_editor.pdf.split_booklet import booklet_a3_to_a4
from music_score_editor.pdf.fix_a4_to_a3 import crop_to_paper
from music_score_editor.pdf.rotate import rotate_pdf
from music_score_editor.pdf.swap import swap_pages
from music_score_editor.pdf.label import (
    OpenAIError,
    label_pdfs,
    read_instrument_with_openai,
)


rich_utils.ARGUMENTS_PANEL_TITLE = "引数"
rich_utils.COMMANDS_PANEL_TITLE = "コマンド"
rich_utils.ERRORS_PANEL_TITLE = "エラー"
rich_utils.OPTIONS_PANEL_TITLE = "オプション"
rich_utils.REQUIRED_LONG_STRING = "[必須]"
rich_utils.DEFAULT_STRING = "[既定値: {}]"


class JapaneseUsageMixin:
    def get_params(self, ctx):
        params = super().get_params(ctx)
        for param in params:
            if param.name == "install_completion":
                param.help = "現在のシェル用の補完機能をインストールします。"
            elif param.name == "show_completion":
                param.help = "現在のシェル用の補完設定を表示します。"
        return params

    def get_help_option(self, ctx):
        option = super().get_help_option(ctx)
        if option is not None:
            option.help = "この説明を表示して終了します。"
        return option

    def get_usage(self, ctx):
        return super().get_usage(ctx).replace("Usage:", "使い方:", 1)


class JapaneseCommand(JapaneseUsageMixin, TyperCommand):
    pass


class JapaneseGroup(JapaneseUsageMixin, TyperGroup):
    pass


class JapaneseTyper(typer.Typer):
    def command(self, name=None, **kwargs):
        kwargs.setdefault("cls", JapaneseCommand)
        kwargs.setdefault("options_metavar", "[オプション]")
        return super().command(name, **kwargs)


app = JapaneseTyper(
    cls=JapaneseGroup,
    help="PDF楽譜の編集や、楽譜ファイル・フォルダの整理を行います。",
    options_metavar="[オプション]",
    subcommand_metavar="[コマンド] [引数]...",
)
pdf_app = JapaneseTyper(
    cls=JapaneseGroup,
    help="PDFの分割、結合、ページ編集、変換を行います。",
    options_metavar="[オプション]",
    subcommand_metavar="[コマンド] [引数]...",
)
booklet_app = JapaneseTyper(
    cls=JapaneseGroup,
    help="冊子用PDFの面付けと分割を行います。",
    options_metavar="[オプション]",
    subcommand_metavar="[コマンド] [引数]...",
)
files_app = JapaneseTyper(
    cls=JapaneseGroup,
    help="楽譜ファイルの分類、収集、名前付けを行います。",
    options_metavar="[オプション]",
    subcommand_metavar="[コマンド] [引数]...",
)
folders_app = JapaneseTyper(
    cls=JapaneseGroup,
    help="楽譜用のフォルダ構成を作成します。",
    options_metavar="[オプション]",
    subcommand_metavar="[コマンド] [引数]...",
)


@pdf_app.command(help="PDFを指定したページ数ごとに分割します。")
def split(
    file: Path = typer.Argument(..., metavar="入力PDF"),
    n: int = typer.Option(1, "--n", "-n", help="1つの出力PDFに含めるページ数")
):
    split_by_n(file, n)

@pdf_app.command(help="複数のPDFを1つのファイルに結合します。")
def merge(
    files: list[Path] = typer.Argument(..., metavar="入力PDF...")
):
    merge_pdfs(files)
    
@folders_app.command("create", help="楽譜用のフォルダ構成を作成します。")
def make(
    base_name: Path = typer.Option(
        "music_scores", "--name", "-n", metavar="親フォルダ", help="作成する親フォルダ名"
    ),
    subdir_names: list[Path] = typer.Option(
        [""], "--subdir", "-s", metavar="サブフォルダ", help="作成する最下層フォルダ名"
    )
):
    make_dir(base_name, subdir_names)

@files_app.command(help="楽譜PDFを指定した複数のフォルダに振り分けます。")
def distribute(
    source: Path = typer.Argument(..., metavar="入力フォルダ"),
    destinations: list[Path] = typer.Argument(..., metavar="出力先..."),
):
    for d in destinations:
        distribute_file(source, d)
        
@files_app.command(help="フォルダ内のPDFを1つの出力フォルダに集めます。")
def collect(
    source: Path = typer.Argument(..., metavar="入力フォルダ"),
    destination: Path = typer.Option(
        "outputs",
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="収集したファイルのパス",
    )
):
    collect_pdfs(source, destination)

@files_app.command(help="PDFを指定した名前と通し番号でリネームします。")
def rename(
    directory: Path = typer.Argument(..., metavar="対象フォルダ"),
    filename: str = typer.Argument(..., metavar="ファイル名"),
):
    """指定ディレクトリ内のPDFを <filename>_<通し番号>.pdf にリネームする。"""
    renamed = rename_pdfs(directory, filename)
    typer.echo(f"Renamed {len(renamed)} PDF file(s).")

@pdf_app.command("convert-size", help="PDFをA3またはA4サイズに変換します。")
def resize(
    source: Path = typer.Argument(..., metavar="入力PDF"),
    size: str = typer.Argument(..., metavar="用紙サイズ"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイル"
    )
):
    # -d が指定されていない場合
    if destination is None:
        destination = source.with_name(f"{source.stem}_resized.pdf")

    # ディレクトリが指定された場合
    elif destination.is_dir() or destination.suffix == "":
        destination.mkdir(parents=True, exist_ok=True)
        destination = destination / f"{source.stem}_resized.pdf"

    if size.lower() == "a3":
        combine_a4_to_a3(source, destination)
    elif size.lower() == "a4":
        split_a3_to_a4(source, destination)
    else:
        raise typer.BadParameter("size は 'a3' または 'a4' を指定してください。")
    
@pdf_app.command(help="PDFから指定したページ範囲を抽出します。")
def extract(
    input_pdf: Path = typer.Argument(..., metavar="入力PDF"),
    start_page: int = typer.Argument(..., metavar="開始ページ"),
    end_page: int = typer.Argument(..., metavar="終了ページ"),
    output_pdf: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--name",
        "-n", 
        metavar="出力先",
        help="出力先ファイル"
        )
):
    if output_pdf == None:
        output_pdf = input_pdf.with_name(f"{input_pdf.stem}_extracted.pdf")
    extract_pages(input_pdf, start_page, end_page, output_pdf)

@pdf_app.command(help="PDFから指定したページを削除します。")
def remove(
    input_pdf: Path = typer.Argument(..., metavar="入力PDF"),
    pages_to_remove: list[int] = typer.Argument(..., metavar="削除ページ..."),
    output_pdf: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--name",
        "-n", 
        metavar="出力先",
        help="出力先ファイル"
        )
):
    if output_pdf == None:
        output_pdf = input_pdf.with_name(f"{input_pdf.stem}_removed.pdf")
    remove_pages(input_pdf, pages_to_remove, output_pdf)

@booklet_app.command("impose", help="PDFを冊子印刷用に面付けします。")
def booklet(
    source: Path = typer.Argument(..., metavar="入力PDF"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイル"
    )
):
    impose_booklet(source, destination)
    
@booklet_app.command("split", help="冊子用に面付けされたPDFを分割します。")
def unbooklet(
    source: Path = typer.Argument(..., metavar="入力PDF"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイル"
    )
):
    booklet_a3_to_a4(source, destination)
    
@pdf_app.command("fix-size", help="PDFのページを指定した用紙サイズに合わせます。")
def fixsize(
    source: Path = typer.Argument(..., metavar="入力PDF"),
    paper_size: str = typer.Argument(..., metavar="用紙サイズ"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイル"
    )
):
    crop_to_paper(source, destination, paper_size)
    
@pdf_app.command(help="PDFを指定した角度で回転します。")
def rotate(
    source: Path = typer.Argument(..., metavar="入力PDF"),
    angle: int = typer.Argument(..., metavar="角度"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイル"
    )
):
    rotate_pdf(source, angle, destination)

@pdf_app.command(help="PDFの指定したページ同士を入れ替えます。")
def swap(
    source: Path = typer.Argument(..., metavar="入力PDFまたはフォルダ"),
    pages: list[int] = typer.Argument(
        ..., metavar="ページ番号...", help="1始まり。先頭から2つずつ組にして交換します。"
    ),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ファイルまたはディレクトリ"
    )
):
    """指定したページ同士を入れ替える。ディレクトリを指定すると含まれるPDFすべてに適用する。"""
    swap_pages(source, pages, destination)

@files_app.command(
    help="楽譜のヘッダーから楽器名を判定し、ファイル名を付けます。"
)
def label(
    source: Path = typer.Argument(..., metavar="入力PDFまたはフォルダ"),
    title: Optional[str] = typer.Option(
        None,
        "--title",
        "-t",
        metavar="曲名",
        help="曲名。省略時はPDFヘッダーから推定する",
    ),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        metavar="出力先",
        help="出力先ディレクトリ。省略時は元の場所でリネームする",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="リネームせず、推定ファイル名だけ表示する",
    ),
    ai_instrument: bool = typer.Option(
        False,
        "--ai-instrument",
        help="OpenAI APIで楽器とパート番号を判定する",
    ),
):
    try:
        label_pdfs(
            source,
            title=title,
            destination=destination,
            dry_run=dry_run,
            instrument_reader=read_instrument_with_openai if ai_instrument else None,
        )
    except OpenAIError as exc:
        raise typer.BadParameter(str(exc)) from exc


pdf_app.add_typer(booklet_app, name="booklet")
app.add_typer(pdf_app, name="pdf")
app.add_typer(files_app, name="files")
app.add_typer(folders_app, name="folders")

# Keep the previous flat command names available without advertising them as the
# preferred interface in the top-level help.
for legacy_name, command in (
    ("split", split),
    ("merge", merge),
    ("make", make),
    ("distribute", distribute),
    ("collect", collect),
    ("rename", rename),
    ("resize", resize),
    ("extract", extract),
    ("remove", remove),
    ("booklet", booklet),
    ("unbooklet", unbooklet),
    ("fixsize", fixsize),
    ("rotate", rotate),
    ("swap", swap),
    ("label", label),
):
    app.command(name=legacy_name, hidden=True)(command)


if __name__ == "__main__":
    app()