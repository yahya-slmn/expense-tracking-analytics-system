"""The test workflow runs with least privilege and pinned actions (text checks; PyYAML is not installed)."""
import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "tests.yml"


def workflow_text():
    assert WORKFLOW.is_file(), f"missing {WORKFLOW}: nothing runs the tests on pull requests"
    return WORKFLOW.read_text()


def test_runs_on_pull_requests_and_pushes_to_main_only():
    text = workflow_text()
    on_block = re.search(r"^on:\n((?:[ \t]+.*\n|\n)+)", text, re.M)
    assert on_block, "no on: block"
    triggers = re.findall(r"^  (\w+):", on_block.group(1), re.M)
    assert triggers == ["pull_request", "push"], f"unexpected triggers: {triggers}"
    assert re.search(r"push:\n\s+branches:\s*\[\s*main\s*\]", on_block.group(1)), "push is not limited to main"
    assert "pull_request_target" not in text


def test_token_can_only_read_and_no_secrets_are_used():
    text = workflow_text()
    assert re.search(r"^permissions:\n  contents: read\n", text, re.M), "top-level permissions are not contents: read"
    assert "secrets." not in text, "the workflow uses a secret"


def test_every_action_is_pinned_to_a_full_commit_sha_with_its_tag():
    text = workflow_text()
    uses = re.findall(r"uses:\s*(\S+)(.*)", text)
    assert uses, "the workflow uses no actions"
    for ref, rest in uses:
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", ref), f"not pinned to a full commit SHA: {ref}"
        assert re.search(r"#\s*v\d+\.\d+\.\d+", rest), f"no release tag comment for {ref}"


def test_run_commands_with_colon_space_are_quoted():
    # In a plain (unquoted) YAML value, ": " starts a mapping, so GitHub cannot
    # parse the file (e.g. "--only-binary :all: -r requirements.txt").
    for value in re.findall(r"^\s*run:\s*(.+)$", workflow_text(), re.M):
        if value[0] not in "'\"|>":
            assert ": " not in value and not value.rstrip().endswith(":"), (
                f"unquoted run value contains ': ' or ends with ':', which breaks the YAML: {value}"
            )


def test_checkout_does_not_keep_the_token():
    assert re.search(r"persist-credentials:\s*false", workflow_text())


def test_installs_with_hashes_and_wheels_only_then_runs_pytest():
    text = workflow_text()
    assert "ubuntu-24.04" in text and re.search(r"timeout-minutes:\s*10\b", text)
    assert re.search(r'python-version:\s*"3\.11"', text)
    installs = re.findall(r"pip install (.*)", text)
    assert installs, "no pip install step"
    for line in installs:
        assert "--require-hashes" in line and "--only-binary :all:" in line, f"unsafe install: {line}"
    assert any("-r requirements.txt" in line for line in installs), "requirements.txt is not installed on its own"
    assert re.search(r"python -m pytest", text), "pytest does not run"
