from pathlib import Path

from conversor_md.converter import MarkItDownLocalConverter
from conversor_md.models import ConversionJob, ConversionStatus


def test_converts_text_file_with_markitdown(tmp_path: Path) -> None:
    source = tmp_path / "nota.txt"
    destination = tmp_path / "nota.md"
    source.write_text("Hola desde MarkItDown", encoding="utf-8")

    result = MarkItDownLocalConverter().convert_file(
        ConversionJob(source=source, destination=destination),
        overwrite=False,
    )

    assert result.status == ConversionStatus.CONVERTED
    assert "Hola desde MarkItDown" in destination.read_text(encoding="utf-8")
