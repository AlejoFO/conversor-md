"""File discovery and output path rules."""

from pathlib import Path

from .models import ConversionJob

DEFAULT_INPUT_DIR = Path("input")
DEFAULT_OUTPUT_DIR = Path("output")

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".pdf",
        ".docx",
        ".pptx",
        ".xlsx",
        ".xls",
        ".html",
        ".htm",
        ".csv",
        ".json",
        ".xml",
        ".txt",
        ".zip",
        ".epub",
    }
)


def normalize_extensions(raw_extensions: str | None) -> frozenset[str]:
    """Parse a comma-separated extension list, defaulting to supported formats."""

    if raw_extensions is None:
        return SUPPORTED_EXTENSIONS

    extensions: set[str] = set()
    for item in raw_extensions.split(","):
        extension = item.strip().lower()
        if not extension:
            continue
        if not extension.startswith("."):
            extension = f".{extension}"
        extensions.add(extension)

    return frozenset(extensions)


def is_supported_file(path: Path, extensions: frozenset[str]) -> bool:
    """Return whether a path is a regular file with an allowed extension."""

    return path.is_file() and path.suffix.lower() in extensions


def discover_files(
    input_path: Path,
    *,
    recursive: bool,
    extensions: frozenset[str],
) -> list[Path]:
    """Find supported files for a file or directory input."""

    if input_path.is_file():
        return [input_path] if is_supported_file(input_path, extensions) else []

    pattern = "**/*" if recursive else "*"
    return sorted(
        path
        for path in input_path.glob(pattern)
        if is_supported_file(path, extensions)
    )


def default_output_path(input_path: Path) -> Path:
    """Return the default output path for a file or directory input."""

    if input_path.is_file():
        return DEFAULT_OUTPUT_DIR / input_path.with_suffix(".md").name
    return DEFAULT_OUTPUT_DIR


def looks_like_markdown_file(path: Path) -> bool:
    """Return whether a user-provided output path looks like a Markdown file."""

    return path.suffix.lower() == ".md"


def resolve_file_destination(source: Path, output_path: Path | None) -> Path:
    """Resolve the Markdown destination for a single input file."""

    if output_path is None:
        return default_output_path(source)
    if looks_like_markdown_file(output_path):
        return output_path
    return output_path / source.with_suffix(".md").name


def validate_output_path(input_path: Path, output_path: Path | None) -> str | None:
    """Return a validation error for unsupported input/output combinations."""

    if output_path is None:
        return None
    if input_path.is_file():
        if output_path.suffix and not looks_like_markdown_file(output_path):
            return "--output debe terminar en .md o no tener extension para archivos."
        return None
    if output_path.suffix:
        return "--output debe ser una carpeta cuando la entrada es una carpeta."
    return None


def build_jobs(
    input_path: Path,
    output_path: Path | None,
    *,
    recursive: bool,
    extensions: frozenset[str],
) -> list[ConversionJob]:
    """Build conversion jobs with deterministic destination paths."""

    destination_root = output_path or default_output_path(input_path)
    files = discover_files(input_path, recursive=recursive, extensions=extensions)

    if input_path.is_file():
        return [
            ConversionJob(
                source=files[0],
                destination=resolve_file_destination(files[0], output_path),
            )
        ] if files else []

    return [
        ConversionJob(
            source=file_path,
            destination=(destination_root / file_path.relative_to(input_path)).with_suffix(
                ".md"
            ),
        )
        for file_path in files
    ]
