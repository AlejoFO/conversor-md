from pathlib import Path
from types import SimpleNamespace

import conversor_md.converter as converter_module
from conversor_md.converter import MarkItDownLocalConverter, run_jobs
from conversor_md.models import (
    ConversionErrorType,
    ConversionJob,
    ConversionResult,
    ConversionStatus,
)


class FakeConverter:
    def convert_file(self, job: ConversionJob, *, overwrite: bool) -> ConversionResult:
        return ConversionResult(
            source=job.source,
            destination=job.destination,
            status=ConversionStatus.CONVERTED,
            message=f"overwrite={overwrite}",
        )


def test_run_jobs_collects_results(tmp_path: Path) -> None:
    job = ConversionJob(
        source=tmp_path / "a.txt",
        destination=tmp_path / "a.md",
    )

    results = run_jobs([job], FakeConverter(), overwrite=True)

    assert len(results) == 1
    assert results[0].status == ConversionStatus.CONVERTED
    assert results[0].message == "overwrite=True"


def test_run_jobs_with_workers_preserves_result_order(tmp_path: Path) -> None:
    jobs = [
        ConversionJob(source=tmp_path / "a.txt", destination=tmp_path / "a.md"),
        ConversionJob(source=tmp_path / "b.txt", destination=tmp_path / "b.md"),
    ]

    results = run_jobs(jobs, FakeConverter(), overwrite=False, workers=2)

    assert [result.source.name for result in results] == ["a.txt", "b.txt"]


def test_converter_skips_existing_destination_without_overwrite(tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    destination = tmp_path / "a.md"
    source.write_text("hola", encoding="utf-8")
    destination.write_text("previo", encoding="utf-8")
    converter = MarkItDownLocalConverter()

    result = converter.convert_file(
        ConversionJob(source=source, destination=destination),
        overwrite=False,
    )

    assert result.status == ConversionStatus.SKIPPED
    assert destination.read_text(encoding="utf-8") == "previo"


def test_converter_writes_markdown(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    destination = tmp_path / "out" / "a.md"
    source.write_text("hola", encoding="utf-8")
    converter = MarkItDownLocalConverter()

    monkeypatch.setattr(
        converter._markitdown,
        "convert_local",
        lambda path: SimpleNamespace(markdown="# Hola", text_content="# Hola"),
    )

    result = converter.convert_file(
        ConversionJob(source=source, destination=destination),
        overwrite=False,
    )

    assert result.status == ConversionStatus.CONVERTED
    assert destination.read_text(encoding="utf-8") == "# Hola"


def test_converter_classifies_markitdown_errors_as_conversion(
    monkeypatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "a.txt"
    destination = tmp_path / "a.md"
    source.write_text("hola", encoding="utf-8")
    converter = MarkItDownLocalConverter()

    def raise_conversion_error(path: Path):
        raise ValueError("formato no soportado")

    monkeypatch.setattr(converter._markitdown, "convert_local", raise_conversion_error)

    result = converter.convert_file(
        ConversionJob(source=source, destination=destination),
        overwrite=False,
    )

    assert result.status == ConversionStatus.FAILED
    assert result.error_type == ConversionErrorType.CONVERSION


def test_converter_classifies_write_errors_as_write(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    destination = tmp_path / "a.md"
    source.write_text("hola", encoding="utf-8")
    converter = MarkItDownLocalConverter()
    original_write_text = Path.write_text

    monkeypatch.setattr(
        converter._markitdown,
        "convert_local",
        lambda path: SimpleNamespace(markdown="# Hola", text_content="# Hola"),
    )

    def raise_for_destination(path: Path, *args, **kwargs):
        if path == destination:
            raise OSError("sin permiso")
        return original_write_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", raise_for_destination)

    result = converter.convert_file(
        ConversionJob(source=source, destination=destination),
        overwrite=False,
    )

    assert result.status == ConversionStatus.FAILED
    assert result.error_type == ConversionErrorType.WRITE


def test_converter_configures_markitdown_with_docintel_endpoint(monkeypatch) -> None:
    captured_kwargs = {}

    class FakeMarkItDown:
        def __init__(self, **kwargs):
            captured_kwargs.update(kwargs)

    monkeypatch.setattr(converter_module, "MarkItDown", FakeMarkItDown)

    MarkItDownLocalConverter(
        docintel_endpoint="https://example.cognitiveservices.azure.com/"
    )

    assert captured_kwargs == {
        "enable_plugins": False,
        "docintel_endpoint": "https://example.cognitiveservices.azure.com/",
    }
