"""`ithamar bench` must not pass when it scored nothing.

bench() skips any PDF without a .truth.json, so an empty or mistyped folder
used to print "across 0 statements: 0" and exit 0, and a script gating on
the exit code passed without anything being checked.
"""

from __future__ import annotations

from ithamar import cli


def test_bench_empty_folder_exits_2(tmp_path, capsys):
    assert cli.main(["bench", str(tmp_path)]) == 2
    assert f"no statements with a .truth.json found in {tmp_path}" in capsys.readouterr().err


def test_bench_missing_folder_exits_2(tmp_path, capsys):
    missing = tmp_path / "typo"
    assert cli.main(["bench", str(missing)]) == 2
    assert "no statements with a .truth.json found" in capsys.readouterr().err


def test_bench_pdf_without_truth_exits_2(tmp_path, capsys):
    (tmp_path / "statement.pdf").write_bytes(b"%PDF-1.4\n")
    assert cli.main(["bench", str(tmp_path)]) == 2
    assert "no statements with a .truth.json found" in capsys.readouterr().err


def test_bench_generated_statements_still_pass(tmp_path, capsys):
    assert cli.main(["bench", str(tmp_path), "--generate", "2"]) == 0
    assert "false-verified rows across 2 statements: 0" in capsys.readouterr().out
