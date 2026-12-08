import io
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pypdf import PdfWriter, PageObject

import music_score_editor.pdf.label as label_module
from music_score_editor.pdf.label import infer_label, label_pdfs


def _touch_pdf(path: Path) -> None:
    writer = PdfWriter()
    writer.add_page(PageObject.create_blank_page(width=595, height=842))
    with path.open("wb") as f:
        writer.write(f)


def test_infer_label_from_header_text():
    text = "The Stars and Stripes Forever\n1st Flute\nMarch"
    assert infer_label(text) == ("The Stars and Stripes Forever", "Fl1")


def test_label_pdfs_renames_directory_with_injected_text(tmp_path):
    input_dir = tmp_path / "scores"
    input_dir.mkdir()
    first = input_dir / "a.pdf"
    second = input_dir / "b.pdf"
    _touch_pdf(first)
    _touch_pdf(second)

    texts = {
        first.resolve(): "1st Flute",
        second.resolve(): "Trumpet 2",
    }

    planned = label_pdfs(
        input_dir,
        title="星条旗",
        text_reader=lambda path: texts[path.resolve()],
    )

    names = {target.name for _, target in planned}
    assert names == {"星条旗_Fl1.pdf", "星条旗_Tp2.pdf"}
    assert (input_dir / "星条旗_Fl1.pdf").exists()
    assert (input_dir / "星条旗_Tp2.pdf").exists()


def test_label_pdfs_dry_run_does_not_rename(tmp_path):
    pdf_path = tmp_path / "part.pdf"
    _touch_pdf(pdf_path)

    planned = label_pdfs(
        pdf_path,
        title="星条旗",
        dry_run=True,
        text_reader=lambda _path: "Clarinet",
    )

    assert planned[0][1].name == "星条旗_Cl.pdf"
    assert pdf_path.exists()
    assert not (tmp_path / "星条旗_Cl.pdf").exists()


def test_label_pdfs_uses_injected_instrument_reader(tmp_path):
    pdf_path = tmp_path / "part.pdf"
    _touch_pdf(pdf_path)

    planned = label_pdfs(
        pdf_path,
        title="星条旗",
        dry_run=True,
        text_reader=lambda _path: "Title only",
        instrument_reader=lambda _path: "Tp2",
    )

    assert planned[0][1].name == "星条旗_Tp2.pdf"


def test_ai_instrument_with_title_override_does_not_run_ocr(tmp_path):
    pdf_path = tmp_path / "part.pdf"
    _touch_pdf(pdf_path)

    def unused_text_reader(_path):
        raise AssertionError("OCR should not run with an explicit title and AI reader")

    planned = label_pdfs(
        pdf_path,
        title="星条旗",
        dry_run=True,
        text_reader=unused_text_reader,
        instrument_reader=lambda _path: "Tb1",
    )

    assert planned[0][1].name == "星条旗_Tb1.pdf"


def test_openai_instrument_reader_sends_header_and_parses_prediction(monkeypatch):
    class FakeImage:
        def save(self, output, format):
            assert format == "PNG"
            output.write(b"header image")

    monkeypatch.setattr(label_module, "_render_header", lambda _path: FakeImage())
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.delenv("MSC_OPENAI_MODEL", raising=False)
    request_data = {}

    def fake_urlopen(request, timeout):
        request_data["payload"] = json.loads(request.data)
        request_data["authorization"] = request.get_header("Authorization")
        request_data["timeout"] = timeout
        response = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {"instrument": "Fl", "part": "1", "confidence": 0.95}
                        )
                    }
                }
            ]
        }
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(label_module.urllib.request, "urlopen", fake_urlopen)

    instrument = label_module.read_instrument_with_openai(Path("part.pdf"))

    assert instrument == "Fl1"
    assert request_data["payload"]["model"] == "gpt-4.1-mini"
    assert request_data["authorization"] == "Bearer test-api-key"
    assert request_data["timeout"] == 90
    assert request_data["payload"]["messages"][0]["content"][1]["type"] == "image_url"


def test_openai_instrument_reader_skips_low_confidence(monkeypatch):
    class FakeImage:
        def save(self, output, format):
            output.write(b"header image")

    monkeypatch.setattr(label_module, "_render_header", lambda _path: FakeImage())
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    response = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {"instrument": "Fl", "part": None, "confidence": 0.4}
                    )
                }
            }
        ]
    }
    monkeypatch.setattr(
        label_module.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: io.BytesIO(json.dumps(response).encode()),
    )

    assert label_module.read_instrument_with_openai(Path("part.pdf")) is None


def test_openai_instrument_reader_surfaces_connection_errors(monkeypatch):
    import urllib.error

    class FakeImage:
        def save(self, output, format):
            output.write(b"header image")

    monkeypatch.setattr(label_module, "_render_header", lambda _path: FakeImage())
    monkeypatch.setenv("OPENAI_API_KEY", "test-api-key")
    monkeypatch.setattr(
        label_module.urllib.request,
        "urlopen",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            urllib.error.URLError("connection refused")
        ),
    )

    with pytest.raises(RuntimeError, match="OpenAI API"):
        label_module.read_instrument_with_openai(Path("part.pdf"))


def test_openai_instrument_reader_requires_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        label_module.read_instrument_with_openai(Path("part.pdf"))
