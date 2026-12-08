from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

from pypdf import PdfReader

from music_score_editor.file.instruments import (
    INSTRUMENT_ABBREVIATIONS,
    build_score_filename,
    detect_instrument,
    detect_title,
)

_OPENAI_CHAT_COMPLETIONS_URL = "https://api.openai.com/v1/chat/completions"
_DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"
_MIN_AI_CONFIDENCE = 0.7


class OpenAIError(RuntimeError):
    pass


def _iter_input_pdfs(input_path: Path) -> list[Path]:
    if input_path.is_dir():
        return sorted(
            p for p in input_path.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"
        )
    return [input_path]


def _extract_text_layer(pdf_path: Path) -> str:
    reader = PdfReader(pdf_path)
    if not reader.pages:
        return ""
    return reader.pages[0].extract_text() or ""


def _render_header(pdf_path: Path, header_fraction: float = 0.28):
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        page = pdf[0]
        image = page.render(scale=2.5).to_pil()
    finally:
        pdf.close()

    width, height = image.size
    return image.crop((0, 0, width, max(1, int(height * header_fraction))))


def _ocr_header(pdf_path: Path, header_fraction: float = 0.28) -> str:
    import pytesseract

    header = _render_header(pdf_path, header_fraction)

    try:
        return pytesseract.image_to_string(header, lang="jpn+eng")
    except pytesseract.TesseractError:
        return pytesseract.image_to_string(header, lang="eng")


def read_instrument_with_openai(pdf_path: Path) -> str | None:
    """Use OpenAI's vision API to identify the instrument and part."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise OpenAIError(
            "OPENAI_API_KEY is not set. Set it in the environment before using "
            "--ai-instrument."
        )

    header = _render_header(pdf_path)
    image_buffer = io.BytesIO()
    header.save(image_buffer, format="PNG")

    prompt = (
        "Read only the instrument and part number printed on this sheet-music page. "
        "Do not infer them from the piece title. Return JSON with exactly these keys: "
        '"instrument" (the canonical abbreviation in the supplied schema or null), '
        '"part" (a string "1", "2", "3", or "4", or null), and '
        '"confidence" (a number from 0 to 1). If the instrument is unclear, '
        'set "instrument" to null and "confidence" to 0. '
        "Normalize ordinals such as 1st, I, and 第一 to the corresponding number."
    )
    image_data = base64.b64encode(image_buffer.getvalue()).decode("ascii")
    payload = {
        "model": os.environ.get("MSC_OPENAI_MODEL", _DEFAULT_OPENAI_MODEL),
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/png;base64,{image_data}",
                            "detail": "high",
                        },
                    },
                ],
            }
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "instrument_part",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "instrument": {
                            "type": ["string", "null"],
                            "enum": sorted(INSTRUMENT_ABBREVIATIONS) + [None],
                        },
                        "part": {
                            "type": ["string", "null"],
                            "enum": ["1", "2", "3", "4", None],
                        },
                        "confidence": {
                            "type": "number",
                            "minimum": 0,
                            "maximum": 1,
                        },
                    },
                    "required": ["instrument", "part", "confidence"],
                    "additionalProperties": False,
                },
            },
        },
        "temperature": 0,
    }
    request = urllib.request.Request(
        _OPENAI_CHAT_COMPLETIONS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise OpenAIError(f"OpenAI API returned HTTP {exc.code}: {details}") from exc
    except urllib.error.URLError as exc:
        raise OpenAIError(f"Cannot connect to the OpenAI API: {exc.reason}") from exc

    try:
        prediction = json.loads(result["choices"][0]["message"]["content"])
        instrument = prediction["instrument"]
        part = prediction["part"]
        confidence = prediction["confidence"]
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise OpenAIError("OpenAI returned an invalid instrument result.") from exc

    if (
        not isinstance(confidence, (int, float))
        or isinstance(confidence, bool)
        or not 0 <= confidence <= 1
    ):
        raise OpenAIError(f"OpenAI returned an invalid confidence: {confidence!r}")
    if instrument is not None and instrument not in INSTRUMENT_ABBREVIATIONS:
        raise OpenAIError(f"OpenAI returned an unsupported instrument: {instrument!r}")
    if part is not None and str(part) not in {"1", "2", "3", "4"}:
        raise OpenAIError(f"OpenAI returned an unsupported part number: {part!r}")
    if instrument is None:
        return None
    if confidence < _MIN_AI_CONFIDENCE:
        return None

    return f"{instrument}{part}" if part is not None else instrument


def collect_header_text(pdf_path: Path) -> str:
    """1ページ目の文字レイヤーと、スキャン用のヘッダーOCR結果を合わせる。"""
    chunks = [_extract_text_layer(pdf_path)]
    try:
        chunks.append(_ocr_header(pdf_path))
    except Exception as exc:
        print(f"OCRをスキップしました ({pdf_path.name}): {exc}")
    return "\n".join(chunk for chunk in chunks if chunk.strip())


def infer_label(text: str, title_override: str | None = None) -> tuple[str, str] | None:
    instrument = detect_instrument(text)
    title = detect_title(text, title_override)
    if not instrument or not title:
        return None
    return title, instrument


def _unique_path(path: Path, reserved: set[Path] | None = None) -> Path:
    reserved = reserved or set()
    candidate = path
    stem = path.stem
    suffix = path.suffix
    index = 2
    while candidate.exists() or candidate.resolve() in reserved:
        candidate = path.with_name(f"{stem}-{index}{suffix}")
        index += 1
    return candidate


def label_pdfs(
    source: str | Path,
    title: str | None = None,
    destination: str | Path | None = None,
    dry_run: bool = False,
    text_reader=collect_header_text,
    instrument_reader=None,
) -> list[tuple[Path, Path]]:
    """楽譜ヘッダーから曲名と楽器略称を推定し、<曲名>_<略称>.pdf にリネームする。"""
    source_path = Path(source)
    if not source_path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {source}")

    pdfs = _iter_input_pdfs(source_path)
    if not pdfs:
        raise FileNotFoundError(f"PDFファイルが見つかりません: {source}")

    dest_dir: Path | None = None
    if destination is not None:
        dest_dir = Path(destination)
        if not dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)

    planned: list[tuple[Path, Path]] = []
    reserved: set[Path] = set()
    for pdf_path in pdfs:
        text = (
            ""
            if title is not None and instrument_reader is not None
            else text_reader(pdf_path)
        )
        detected_title = detect_title(text, title)
        instrument = (
            instrument_reader(pdf_path)
            if instrument_reader is not None
            else detect_instrument(text)
        )
        if not instrument or not detected_title:
            print(f"推定できませんでした: {pdf_path.name}")
            continue
        filename = build_score_filename(detected_title, instrument)
        target_dir = dest_dir if dest_dir is not None else pdf_path.parent
        target = _unique_path(target_dir / filename, reserved)
        reserved.add(target.resolve())
        planned.append((pdf_path, target))
        action = "提案" if dry_run else "リネーム"
        print(f"{action}: {pdf_path.name} → {target.name}")

    if dry_run:
        return planned

    # 衝突回避のため一時名を経由する
    temps: list[tuple[Path, Path]] = []
    for source_pdf, target in planned:
        if source_pdf.resolve() == target.resolve():
            temps.append((source_pdf, target))
            continue
        temp = source_pdf.with_name(f".__msc_label_tmp__{source_pdf.name}")
        source_pdf.rename(temp)
        temps.append((temp, target))

    renamed: list[tuple[Path, Path]] = []
    for temp, target in temps:
        if temp.resolve() != target.resolve():
            target.parent.mkdir(parents=True, exist_ok=True)
            temp.rename(target)
        renamed.append((temp, target))
    return planned
