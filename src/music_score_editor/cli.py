import typer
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
from music_score_editor.pdf.label import label_pdfs

app = typer.Typer()
pdf_app = typer.Typer()
booklet_app = typer.Typer()
files_app = typer.Typer()
folders_app = typer.Typer()


@pdf_app.command()
def split(
    file: Path,
    n: int = typer.Option(1, "--n", "-n", help="1つの出力PDFに含めるページ数")
):
    split_by_n(file, n)

@pdf_app.command()
def merge(
    files: list[Path]
):
    merge_pdfs(files)
    
@folders_app.command("create")
def make(
    base_name: Path = typer.Option("music_scores", "--name", "-n", help="ディレクトリ名"),
    subdir_names: list[Path] = typer.Option([""], "--subdir", "-s", help="最下層のディレクトリ名")
):
    make_dir(base_name, subdir_names)

@files_app.command()
def distribute(
    source: Path,
    destinations: list[Path]
):
    for d in destinations:
        distribute_file(source, d)
        
@files_app.command()
def collect(
    source: Path,
    destination: Path = typer.Option(
        "outputs",
        "--output",
        "-o",
        "--destination",
        "-d",
        help="収集したファイルのパス",
    )
):
    collect_pdfs(source, destination)

@files_app.command()
def rename(
    directory: Path,
    filename: str,
):
    """指定ディレクトリ内のPDFを <filename>_<通し番号>.pdf にリネームする。"""
    renamed = rename_pdfs(directory, filename)
    typer.echo(f"Renamed {len(renamed)} PDF file(s).")

@pdf_app.command("convert-size")
def resize(
    source: Path,
    size: str,
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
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
    
@pdf_app.command()
def extract(
    input_pdf: Path, 
    start_page: int, 
    end_page: int, 
    output_pdf: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--name",
        "-n", 
        help="出力先ファイル"
        )
):
    if output_pdf == None:
        output_pdf = input_pdf.with_name(f"{input_pdf.stem}_extracted.pdf")
    extract_pages(input_pdf, start_page, end_page, output_pdf)

@pdf_app.command()
def remove(
    input_pdf: Path, 
    pages_to_remove: list[int],
    output_pdf: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--name",
        "-n", 
        help="出力先ファイル"
        )
):
    if output_pdf == None:
        output_pdf = input_pdf.with_name(f"{input_pdf.stem}_removed.pdf")
    remove_pages(input_pdf, pages_to_remove, output_pdf)

@booklet_app.command("impose")
def booklet(
    source: Path,
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ファイル"
    )
):
    impose_booklet(source, destination)
    
@booklet_app.command("split")
def unbooklet(
    source: Path,
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ファイル"
    )
):
    booklet_a3_to_a4(source, destination)
    
@pdf_app.command("fix-size")
def fixsize(
    source: Path,
    paper_size: str,
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ファイル"
    )
):
    crop_to_paper(source, destination, paper_size)
    
@pdf_app.command()
def rotate(
    source: Path,
    angle: int,
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ファイル"
    )
):
    rotate_pdf(source, angle, destination)

@pdf_app.command()
def swap(
    source: Path,
    pages: list[int] = typer.Argument(..., help="入れ替えるページ番号（1始まり、2つずつ組）"),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ファイルまたはディレクトリ"
    )
):
    """指定したページ同士を入れ替える。ディレクトリを指定すると含まれるPDFすべてに適用する。"""
    swap_pages(source, pages, destination)

@files_app.command()
def label(
    source: Path,
    title: Optional[str] = typer.Option(
        None,
        "--title",
        "-t",
        help="曲名。省略時はPDFヘッダーから推定する",
    ),
    destination: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        "--destination",
        "-d",
        help="出力先ディレクトリ。省略時は元の場所でリネームする",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="リネームせず、推定ファイル名だけ表示する",
    ),
):
    """スキャン譜のヘッダーから曲名と楽器を推定し、<曲名>_<略称>.pdf にリネームする。"""
    label_pdfs(source, title=title, destination=destination, dry_run=dry_run)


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