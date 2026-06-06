from pathlib import Path

from conversor_md.files import (
    build_jobs,
    default_output_path,
    discover_files,
    normalize_extensions,
    validate_output_path,
)


def test_normalize_extensions_defaults_to_supported_formats() -> None:
    extensions = normalize_extensions(None)

    assert ".pdf" in extensions
    assert ".docx" in extensions


def test_normalize_extensions_accepts_commas_and_missing_dots() -> None:
    extensions = normalize_extensions("pdf, .docx, html")

    assert extensions == frozenset({".pdf", ".docx", ".html"})


def test_default_output_for_file_is_markdown_sibling(tmp_path: Path) -> None:
    source = tmp_path / "documento.pdf"
    source.write_text("contenido", encoding="utf-8")

    assert default_output_path(source) == Path("output") / "documento.md"


def test_default_output_for_directory_is_output_dir(tmp_path: Path) -> None:
    assert default_output_path(tmp_path) == Path("output")


def test_discover_files_non_recursive(tmp_path: Path) -> None:
    root_file = tmp_path / "a.pdf"
    nested_dir = tmp_path / "nested"
    nested_file = nested_dir / "b.pdf"
    ignored_file = tmp_path / "c.exe"
    nested_dir.mkdir()
    root_file.write_text("a", encoding="utf-8")
    nested_file.write_text("b", encoding="utf-8")
    ignored_file.write_text("c", encoding="utf-8")

    files = discover_files(
        tmp_path,
        recursive=False,
        extensions=frozenset({".pdf"}),
    )

    assert files == [root_file]


def test_discover_files_recursive(tmp_path: Path) -> None:
    root_file = tmp_path / "a.pdf"
    nested_dir = tmp_path / "nested"
    nested_file = nested_dir / "b.pdf"
    nested_dir.mkdir()
    root_file.write_text("a", encoding="utf-8")
    nested_file.write_text("b", encoding="utf-8")

    files = discover_files(
        tmp_path,
        recursive=True,
        extensions=frozenset({".pdf"}),
    )

    assert files == [root_file, nested_file]


def test_build_jobs_for_file_with_default_output(tmp_path: Path) -> None:
    source = tmp_path / "documento.pdf"
    source.write_text("contenido", encoding="utf-8")

    jobs = build_jobs(
        source,
        None,
        recursive=False,
        extensions=frozenset({".pdf"}),
    )

    assert len(jobs) == 1
    assert jobs[0].source == source
    assert jobs[0].destination == Path("output") / "documento.md"


def test_build_jobs_for_file_with_markdown_output_file(tmp_path: Path) -> None:
    source = tmp_path / "documento.pdf"
    output = tmp_path / "salida.md"
    source.write_text("contenido", encoding="utf-8")

    jobs = build_jobs(
        source,
        output,
        recursive=False,
        extensions=frozenset({".pdf"}),
    )

    assert len(jobs) == 1
    assert jobs[0].destination == output


def test_build_jobs_for_file_with_output_directory(tmp_path: Path) -> None:
    source = tmp_path / "documento.pdf"
    output_dir = tmp_path / "salidas"
    source.write_text("contenido", encoding="utf-8")

    jobs = build_jobs(
        source,
        output_dir,
        recursive=False,
        extensions=frozenset({".pdf"}),
    )

    assert len(jobs) == 1
    assert jobs[0].destination == output_dir / "documento.md"


def test_build_jobs_for_directory_preserves_relative_paths(tmp_path: Path) -> None:
    source_dir = tmp_path / "docs"
    nested_dir = source_dir / "nested"
    output_dir = tmp_path / "out"
    nested_dir.mkdir(parents=True)
    source_file = nested_dir / "documento.pdf"
    source_file.write_text("contenido", encoding="utf-8")

    jobs = build_jobs(
        source_dir,
        output_dir,
        recursive=True,
        extensions=frozenset({".pdf"}),
    )

    assert len(jobs) == 1
    assert jobs[0].destination == output_dir / "nested" / "documento.md"


def test_validate_output_path_rejects_file_output_for_directory(tmp_path: Path) -> None:
    output_file = tmp_path / "out.md"

    error = validate_output_path(tmp_path, output_file)

    assert error == "--output debe ser una carpeta cuando la entrada es una carpeta."


def test_validate_output_path_rejects_non_markdown_output_file(
    tmp_path: Path,
) -> None:
    source = tmp_path / "documento.pdf"
    source.write_text("contenido", encoding="utf-8")

    error = validate_output_path(source, tmp_path / "out.txt")

    assert error == "--output debe terminar en .md o no tener extension para archivos."
