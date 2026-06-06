"""Command-line interface for Conversor MD."""

import os
from argparse import ArgumentParser, Namespace
from pathlib import Path
from typing import Sequence

from dotenv import load_dotenv

from .converter import MarkItDownLocalConverter, run_jobs
from .files import (
    DEFAULT_INPUT_DIR,
    build_jobs,
    normalize_extensions,
    validate_output_path,
)
from .models import ConversionResult, ConversionStatus


def build_parser() -> ArgumentParser:
    """Create the CLI argument parser."""

    parser = ArgumentParser(
        prog="conversor-md",
        description="Convierte archivos o carpetas locales a Markdown.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=str(DEFAULT_INPUT_DIR),
        help="Archivo o carpeta local a convertir. Por defecto usa ./input.",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Archivo destino si input es archivo, o carpeta destino si input es carpeta.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Procesa subcarpetas cuando input es una carpeta.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Reemplaza archivos .md existentes.",
    )
    parser.add_argument(
        "--extensions",
        help="Extensiones permitidas separadas por coma. Ejemplo: pdf,docx,html",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Numero de conversiones concurrentes. Por defecto usa 1.",
    )
    parser.add_argument(
        "--use-docintel",
        action="store_true",
        help="Usa Azure Document Intelligence con prebuilt-layout. Puede generar costo.",
    )
    parser.add_argument(
        "--docintel-endpoint",
        help=(
            "Endpoint de Azure Document Intelligence. Si se omite, usa "
            "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT."
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""

    load_environment()
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


def load_environment(dotenv_path: Path | str | None = None) -> None:
    """Load local .env values without overriding existing environment variables."""

    load_dotenv(dotenv_path=dotenv_path, override=False)


def run(args: Namespace) -> int:
    """Validate arguments, run conversions and print a summary."""

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        print(f"Entrada no encontrada: {input_path}")
        return 2

    output_path = Path(args.output).expanduser().resolve() if args.output else None
    output_error = validate_output_path(input_path, output_path)
    if output_error is not None:
        print(output_error)
        return 2

    workers = getattr(args, "workers", 1)
    if workers < 1:
        print("--workers debe ser mayor o igual a 1.")
        return 2

    docintel_endpoint = resolve_docintel_endpoint(args)
    docintel_key = resolve_docintel_key(args)
    docintel_error = validate_docintel_config(args, docintel_endpoint, docintel_key)
    if docintel_error is not None:
        print(docintel_error)
        return 2
    configure_docintel_environment(docintel_key)

    extensions = normalize_extensions(args.extensions)
    jobs = build_jobs(
        input_path,
        output_path,
        recursive=args.recursive,
        extensions=extensions,
    )

    if not jobs:
        print("No se encontraron archivos soportados para convertir.")
        return 1

    results = run_jobs(
        jobs,
        MarkItDownLocalConverter(docintel_endpoint=docintel_endpoint),
        overwrite=args.overwrite,
        workers=workers,
    )
    print_summary(results)

    return 1 if any(result.status == ConversionStatus.FAILED for result in results) else 0


def resolve_docintel_endpoint(args: Namespace) -> str | None:
    """Resolve Document Intelligence endpoint only when cloud mode is explicit."""

    if not args.use_docintel:
        return None

    endpoint = args.docintel_endpoint or os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
    if endpoint is None or endpoint.strip() == "":
        return None
    return endpoint.strip()


def resolve_docintel_key(args: Namespace) -> str | None:
    """Resolve Document Intelligence key only when cloud mode is explicit."""

    if not args.use_docintel:
        return None

    key = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY") or os.getenv("AZURE_API_KEY")
    if key is None or key.strip() == "":
        return None
    return key.strip()


def validate_docintel_config(
    args: Namespace,
    endpoint: str | None,
    key: str | None,
) -> str | None:
    """Return a configuration error when DocIntel is enabled incorrectly."""

    if not args.use_docintel:
        return None
    if endpoint is None:
        return (
            "Azure Document Intelligence requiere --docintel-endpoint o "
            "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT."
        )
    if key is None:
        return (
            "Azure Document Intelligence requiere AZURE_DOCUMENT_INTELLIGENCE_KEY "
            "o AZURE_API_KEY."
        )
    return None


def configure_docintel_environment(key: str | None) -> None:
    """Expose the preferred key variable for MarkItDown when only the alias exists."""

    if key is not None and not os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY"):
        os.environ["AZURE_DOCUMENT_INTELLIGENCE_KEY"] = key


def print_summary(results: list[ConversionResult]) -> None:
    """Print a compact conversion summary."""

    converted = sum(1 for result in results if result.status == ConversionStatus.CONVERTED)
    skipped = sum(1 for result in results if result.status == ConversionStatus.SKIPPED)
    failed = sum(1 for result in results if result.status == ConversionStatus.FAILED)

    print("Resumen de conversion")
    print(f"  Convertidos: {converted}")
    print(f"  Omitidos: {skipped}")
    print(f"  Fallidos: {failed}")

    for result in results:
        destination = result.destination if result.destination is not None else "-"
        print(f"  [{result.status.value}] {result.source} -> {destination}")
        if result.message and result.status != ConversionStatus.CONVERTED:
            error_prefix = f"{result.error_type.value}: " if result.error_type else ""
            print(f"    {error_prefix}{result.message}")


if __name__ == "__main__":
    raise SystemExit(main())
