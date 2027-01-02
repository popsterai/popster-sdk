"""Verify lazy CLI startup, package exports, and shared parser parity."""

import json
import subprocess
import sys

import pytest

from popster_sdk import console, workspace_export
from popster_sdk.cli import _parser, run

FORBIDDEN_FOR_HELP = (
    "popster_sdk.models",
    "httpx",
    "pydantic",
    "popster_sdk.transport",
    "popster_sdk.client",
    "popster_sdk.console",
)


def _run_python(code: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
    )


@pytest.mark.parametrize("flag", ["--help", "--version"])
def test_help_and_version_do_not_eagerly_import_models_or_httpx(flag):
    script = (
        "import json, sys\n"
        "from popster_sdk.cli import run\n"
        "code = None\n"
        "try:\n"
        f"    run([{flag!r}])\n"
        "except SystemExit as exc:\n"
        "    code = exc.code\n"
        f"loaded = [m for m in {FORBIDDEN_FOR_HELP!r} if m in sys.modules]\n"
        "print(json.dumps({'code': code, 'loaded': loaded}), file=sys.stderr)\n"
    )
    proc = _run_python(script)
    report = json.loads(proc.stderr)
    assert report["code"] == 0
    assert report["loaded"] == []
    if flag == "--help":
        assert "usage: popster" in proc.stdout
    else:
        assert proc.stdout.strip()


def test_local_skills_command_skips_models_and_client(tmp_path):
    script = (
        "import json, sys\n"
        "from popster_sdk.cli import run\n"
        f"code = run(['skills', 'install', '--project', {str(tmp_path)!r}])\n"
        "loaded = [\n"
        "    m for m in ('popster_sdk.models', 'pydantic', 'popster_sdk.client', 'popster_sdk.console')\n"
        "    if m in sys.modules\n"
        "]\n"
        "print(json.dumps({'code': code, 'loaded': loaded}), file=sys.stderr)\n"
    )
    proc = _run_python(script)
    report = json.loads(proc.stderr)
    assert report["code"] == 0
    assert report["loaded"] == []
    installed = json.loads(proc.stdout)
    assert len(installed["skills"]) == 5


def test_package_import_is_lazy_and_public_exports_match():
    script = (
        "import json, sys\n"
        "import popster_sdk\n"
        f"after_pkg = [m for m in {FORBIDDEN_FOR_HELP!r} if m in sys.modules]\n"
        "all_names = list(popster_sdk.__all__)\n"
        "dir_names = dir(popster_sdk)\n"
        "from popster_sdk import PopsterError\n"
        "after_err = [m for m in ('popster_sdk.models', 'popster_sdk.client') if m in sys.modules]\n"
        "from popster_sdk import PopsterClient, install\n"
        "from popster_sdk._base import PopsterError as DirectError\n"
        "from popster_sdk.client import PopsterClient as DirectClient\n"
        "missing_raised = False\n"
        "try:\n"
        "    _ = popster_sdk.not_a_real_export\n"
        "except AttributeError:\n"
        "    missing_raised = True\n"
        "print(json.dumps({\n"
        "    'after_pkg': after_pkg,\n"
        "    'after_err': after_err,\n"
        "    'all': all_names,\n"
        "    'in_dir': all(name in dir_names for name in all_names),\n"
        "    'same_client': PopsterClient is DirectClient,\n"
        "    'same_error': PopsterError is DirectError,\n"
        "    'has_install': hasattr(install, 'SKILLS'),\n"
        "    'missing_raised': missing_raised,\n"
        "}))\n"
    )
    proc = _run_python(script)
    result = json.loads(proc.stdout)
    assert result == {
        "after_pkg": [],
        "after_err": [],
        "all": ["PopsterClient", "PopsterError"],
        "in_dir": True,
        "same_client": True,
        "same_error": True,
        "has_install": True,
        "missing_raised": True,
    }


def test_lazy_parser_matches_shared_runtime_parsers():
    actual = _parser()
    expected, expected_sub = console.parser()
    workspace_export.add_export_parser(expected_sub)

    actual_choices = actual._subparsers._group_actions[0].choices
    expected_choices = expected._subparsers._group_actions[0].choices
    for name, expected_parser in expected_choices.items():
        assert name in actual_choices
        assert actual_choices[name].format_help() == expected_parser.format_help()

    # Check root parser preamble and options match the shared runtime.
    actual_lines = actual.format_help().splitlines()
    expected_lines = expected.format_help().splitlines()
    assert actual.description == expected.description
    assert actual_lines[-3:] == expected_lines[-3:]


def test_local_commands_run_through_cli(tmp_path, capsys):
    assert run(["setup", str(tmp_path / "work")]) == 0
    setup_out = json.loads(capsys.readouterr().out)
    assert setup_out["folder"] == str((tmp_path / "work").resolve())

    assert run(["skills", "install", "--project", str(tmp_path / "proj")]) == 0
    skills_out = json.loads(capsys.readouterr().out)
    assert len(skills_out["skills"]) == 5

    assert run(["logout"]) == 0
    assert json.loads(capsys.readouterr().out) == {"signed_out": False}
