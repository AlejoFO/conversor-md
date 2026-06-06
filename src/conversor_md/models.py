"""Shared data models for conversion results."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class ConversionStatus(str, Enum):
    """Possible outcomes for a file conversion attempt."""

    CONVERTED = "converted"
    SKIPPED = "skipped"
    FAILED = "failed"


class ConversionErrorType(str, Enum):
    """Broad failure categories shown in conversion summaries."""

    CONFIGURATION = "configuration"
    CONVERSION = "conversion"
    WRITE = "write"


@dataclass(frozen=True)
class ConversionResult:
    """Result of processing a single input file."""

    source: Path
    destination: Path | None
    status: ConversionStatus
    message: str = ""
    error_type: ConversionErrorType | None = None


@dataclass(frozen=True)
class ConversionJob:
    """A local file conversion job with its target Markdown path."""

    source: Path
    destination: Path
