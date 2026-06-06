"""MarkItDown adapter for local file conversion."""

from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from markitdown import MarkItDown

from .models import ConversionErrorType, ConversionJob, ConversionResult, ConversionStatus


class LocalMarkdownConverter(Protocol):
    """Small protocol to keep batch processing testable."""

    def convert_file(self, job: ConversionJob, *, overwrite: bool) -> ConversionResult:
        """Convert one local file to Markdown."""


class MarkItDownLocalConverter:
    """Convert local files using MarkItDown with plugins disabled by default."""

    def __init__(self, *, docintel_endpoint: str | None = None) -> None:
        kwargs: dict[str, object] = {"enable_plugins": False}
        if docintel_endpoint:
            kwargs["docintel_endpoint"] = docintel_endpoint
        self._markitdown = MarkItDown(**kwargs)

    def convert_file(self, job: ConversionJob, *, overwrite: bool) -> ConversionResult:
        """Convert one local file and write the Markdown destination."""

        if job.destination.exists() and not overwrite:
            return ConversionResult(
                source=job.source,
                destination=job.destination,
                status=ConversionStatus.SKIPPED,
                message="destination exists; use --overwrite to replace it",
            )

        try:
            result = self._markitdown.convert_local(job.source)
            markdown = getattr(result, "markdown", result.text_content)
        except Exception as exc:  # MarkItDown raises format-specific exceptions.
            return ConversionResult(
                source=job.source,
                destination=job.destination,
                status=ConversionStatus.FAILED,
                message=str(exc),
                error_type=ConversionErrorType.CONVERSION,
            )

        try:
            job.destination.parent.mkdir(parents=True, exist_ok=True)
            job.destination.write_text(markdown, encoding="utf-8")
        except OSError as exc:
            return ConversionResult(
                source=job.source,
                destination=job.destination,
                status=ConversionStatus.FAILED,
                message=str(exc),
                error_type=ConversionErrorType.WRITE,
            )

        return ConversionResult(
            source=job.source,
            destination=job.destination,
            status=ConversionStatus.CONVERTED,
            message="converted",
        )


def run_jobs(
    jobs: list[ConversionJob],
    converter: LocalMarkdownConverter,
    *,
    overwrite: bool,
    workers: int = 1,
) -> list[ConversionResult]:
    """Run conversion jobs in order and collect all outcomes."""

    if workers == 1:
        return [converter.convert_file(job, overwrite=overwrite) for job in jobs]

    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(
            executor.map(
                lambda job: converter.convert_file(job, overwrite=overwrite),
                jobs,
            )
        )
