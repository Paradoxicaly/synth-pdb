"""The output format follows the --output extension unless --format is given."""

import logging
from pathlib import Path
from unittest.mock import patch

import pytest

from synth_pdb.main import main


def _run(*args: str) -> None:
    with patch("sys.argv", ["synth-pdb", "--length", "4", "--seed", "1", *args]):
        main()


def _format_of(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"HEADER"):
        return "pdb"
    if data.startswith(b"data_"):
        return "cif"
    # BinaryCIF is a MessagePack map, whose first byte is 0x80-0x8f.
    return "bcif" if data[0] & 0xF0 == 0x80 else "unknown"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("peptide.pdb", "pdb"),
        ("peptide.cif", "cif"),
        ("peptide.CIF", "cif"),
        ("peptide.bcif", "bcif"),
        ("peptide.ent", "pdb"),
        ("peptide", "pdb"),
    ],
)
def test_format_comes_from_the_output_extension(tmp_path: Path, name: str, expected: str) -> None:
    out = tmp_path / name
    _run("--output", str(out))
    assert _format_of(out) == expected


@pytest.mark.parametrize(("fmt", "name"), [("pdb", "x.cif"), ("cif", "x.pdb"), ("bcif", "x.cif")])
def test_explicit_format_wins_with_a_warning(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, fmt: str, name: str
) -> None:
    out = tmp_path / name
    with caplog.at_level(logging.WARNING):
        _run("--format", fmt, "--output", str(out))
    assert _format_of(out) == fmt
    assert any(f"--format {fmt}" in r.message and name in r.message for r in caplog.records)


def test_matching_or_unknown_extension_does_not_warn(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        _run("--format", "cif", "--output", str(tmp_path / "a.cif"))
        _run("--format", "cif", "--output", str(tmp_path / "a.txt"))
    assert not [r for r in caplog.records if "--format" in r.message]
