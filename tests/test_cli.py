from argparse import Namespace
from pathlib import Path

from conversor_md import cli
from conversor_md.models import (
    ConversionErrorType,
    ConversionJob,
    ConversionResult,
    ConversionStatus,
)


class FakeConverter:
    def convert_file(self, job: ConversionJob, *, overwrite: bool) -> ConversionResult:
        job.destination.parent.mkdir(parents=True, exist_ok=True)
        job.destination.write_text("markdown", encoding="utf-8")
        return ConversionResult(
            source=job.source,
            destination=job.destination,
            status=ConversionStatus.CONVERTED,
            message="converted",
        )


class FakeConverterFactory:
    endpoint: str | None = None

    def __call__(self, *, docintel_endpoint: str | None = None) -> FakeConverter:
        self.endpoint = docintel_endpoint
        return FakeConverter()


def test_run_returns_2_when_input_does_not_exist(tmp_path: Path) -> None:
    args = Namespace(
        input=str(tmp_path / "missing.pdf"),
        output=None,
        recursive=False,
        overwrite=False,
        extensions=None,
        workers=1,
        use_docintel=False,
        docintel_endpoint=None,
    )

    assert cli.run(args) == 2


def test_run_converts_file_with_fake_converter(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "a.txt"
    source.write_text("hola", encoding="utf-8")
    args = Namespace(
        input=str(source),
        output=None,
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=1,
        use_docintel=False,
        docintel_endpoint=None,
    )

    monkeypatch.setattr(cli, "MarkItDownLocalConverter", lambda **kwargs: FakeConverter())

    assert cli.run(args) == 0
    assert (tmp_path / "output" / "a.md").read_text(encoding="utf-8") == "markdown"


def test_run_passes_workers_to_run_jobs(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("hola", encoding="utf-8")
    captured_workers = None
    args = Namespace(
        input=str(source),
        output=str(tmp_path / "out.md"),
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=2,
        use_docintel=False,
        docintel_endpoint=None,
    )

    def fake_run_jobs(jobs, converter, *, overwrite: bool, workers: int):
        nonlocal captured_workers
        captured_workers = workers
        return [
            ConversionResult(
                source=jobs[0].source,
                destination=jobs[0].destination,
                status=ConversionStatus.CONVERTED,
            )
        ]

    monkeypatch.setattr(cli, "MarkItDownLocalConverter", lambda **kwargs: FakeConverter())
    monkeypatch.setattr(cli, "run_jobs", fake_run_jobs)

    assert cli.run(args) == 0
    assert captured_workers == 2


def test_run_requires_docintel_endpoint_when_docintel_is_enabled(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", raising=False)
    monkeypatch.setenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", "secret")
    source = tmp_path / "a.txt"
    source.write_text("hola", encoding="utf-8")
    args = Namespace(
        input=str(source),
        output=str(tmp_path / "out.md"),
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=1,
        use_docintel=True,
        docintel_endpoint=None,
    )

    assert cli.run(args) == 2


def test_run_requires_docintel_key_when_docintel_is_enabled(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", raising=False)
    monkeypatch.delenv("AZURE_API_KEY", raising=False)
    source = tmp_path / "a.txt"
    source.write_text("hola", encoding="utf-8")
    args = Namespace(
        input=str(source),
        output=str(tmp_path / "out.md"),
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=1,
        use_docintel=True,
        docintel_endpoint="https://example.cognitiveservices.azure.com/",
    )

    assert cli.run(args) == 2


def test_run_passes_docintel_endpoint_to_converter(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", "secret")
    source = tmp_path / "a.txt"
    output = tmp_path / "a.md"
    source.write_text("hola", encoding="utf-8")
    args = Namespace(
        input=str(source),
        output=str(output),
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=1,
        use_docintel=True,
        docintel_endpoint="https://example.cognitiveservices.azure.com/",
    )
    factory = FakeConverterFactory()

    monkeypatch.setattr(cli, "MarkItDownLocalConverter", factory)

    assert cli.run(args) == 0
    assert factory.endpoint == "https://example.cognitiveservices.azure.com/"
    assert output.read_text(encoding="utf-8") == "markdown"


def test_resolve_docintel_endpoint_uses_environment(monkeypatch) -> None:
    args = Namespace(use_docintel=True, docintel_endpoint=None)
    monkeypatch.setenv(
        "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT",
        "https://env.cognitiveservices.azure.com/",
    )

    assert (
        cli.resolve_docintel_endpoint(args)
        == "https://env.cognitiveservices.azure.com/"
    )


def test_resolve_docintel_endpoint_prefers_argument(monkeypatch) -> None:
    args = Namespace(
        use_docintel=True,
        docintel_endpoint="https://argument.cognitiveservices.azure.com/",
    )
    monkeypatch.setenv(
        "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT",
        "https://env.cognitiveservices.azure.com/",
    )

    assert (
        cli.resolve_docintel_endpoint(args)
        == "https://argument.cognitiveservices.azure.com/"
    )


def test_resolve_docintel_key_uses_preferred_environment(monkeypatch) -> None:
    args = Namespace(use_docintel=True)
    monkeypatch.setenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", "preferred")
    monkeypatch.setenv("AZURE_API_KEY", "alias")

    assert cli.resolve_docintel_key(args) == "preferred"


def test_resolve_docintel_key_uses_api_key_alias(monkeypatch) -> None:
    args = Namespace(use_docintel=True)
    monkeypatch.delenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", raising=False)
    monkeypatch.setenv("AZURE_API_KEY", "alias")

    assert cli.resolve_docintel_key(args) == "alias"


def test_configure_docintel_environment_sets_preferred_key(monkeypatch) -> None:
    monkeypatch.delenv("AZURE_DOCUMENT_INTELLIGENCE_KEY", raising=False)

    cli.configure_docintel_environment("alias")

    assert cli.os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY") == "alias"


def test_run_rejects_file_output_for_directory(tmp_path: Path) -> None:
    source_dir = tmp_path / "docs"
    source_dir.mkdir()
    args = Namespace(
        input=str(source_dir),
        output=str(tmp_path / "out.md"),
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=1,
        use_docintel=False,
        docintel_endpoint=None,
    )

    assert cli.run(args) == 2


def test_run_rejects_invalid_workers(tmp_path: Path) -> None:
    source = tmp_path / "a.txt"
    source.write_text("hola", encoding="utf-8")
    args = Namespace(
        input=str(source),
        output=None,
        recursive=False,
        overwrite=False,
        extensions="txt",
        workers=0,
        use_docintel=False,
        docintel_endpoint=None,
    )

    assert cli.run(args) == 2


def test_print_summary_includes_error_type(capsys, tmp_path: Path) -> None:
    cli.print_summary(
        [
            ConversionResult(
                source=tmp_path / "a.txt",
                destination=tmp_path / "a.md",
                status=ConversionStatus.FAILED,
                message="sin permiso",
                error_type=ConversionErrorType.WRITE,
            )
        ]
    )

    assert "write: sin permiso" in capsys.readouterr().out


def test_load_environment_reads_dotenv_without_overriding_existing_values(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    dotenv_file = tmp_path / ".env"
    dotenv_file.write_text(
        "\n".join(
            [
                "AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=https://dotenv.cognitiveservices.azure.com/",
                "EXISTING_VALUE=from-dotenv",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("EXISTING_VALUE", "from-environment")
    monkeypatch.delenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", raising=False)

    cli.load_environment(dotenv_file)

    assert (
        cli.os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
        == "https://dotenv.cognitiveservices.azure.com/"
    )
    assert cli.os.getenv("EXISTING_VALUE") == "from-environment"
