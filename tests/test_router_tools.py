import pytest

from app.agents.router import route_selected_agents, router_node
from app.agents.tools import get_file, list_files, run_tool, search_code, SNIPPET_LIMIT

FILE_MAP = {
    "src/app.py": "import os\nTOKEN = os.getenv('TOKEN')\n",
    "src/auth/login.py": "def login(user):\n    return check_password(user)\n",
    "README.md": "# Demo",
}


# --- router ---------------------------------------------------------------

def test_router_always_selects_all_four_agents():
    out = router_node({"file_map": FILE_MAP})
    assert out["selected_agents"] == ["quality", "security", "structure", "testing"]
    assert "No obvious tests" in out["router_notes"]["testing"]
    assert "Sensitive" in out["router_notes"]["security"]


def test_router_notes_tests_and_plain_paths():
    out = router_node({"file_map": {"lib/math.py": "", "tests/test_math.py": ""}})
    assert out["router_notes"]["testing"] == "Test-like files detected."
    assert out["router_notes"]["security"].startswith("No obvious sensitive")


def test_route_selected_agents_never_empty():
    assert route_selected_agents({"selected_agents": []}) == ["quality"]
    assert route_selected_agents({"selected_agents": ["security"]}) == ["security"]


# --- tools ----------------------------------------------------------------

def test_list_files_filters_case_insensitively_and_limits():
    assert list_files(FILE_MAP, contains="AUTH") == ["src/auth/login.py"]
    assert len(list_files(FILE_MAP, limit=2)) == 2


def test_get_file_truncates_and_reports_missing():
    big = {"big.py": "x" * (SNIPPET_LIMIT + 500)}
    assert len(get_file(big, "big.py")["content"]) == SNIPPET_LIMIT
    assert get_file(FILE_MAP, "nope.py") == {"path": "nope.py", "found": False, "content": ""}


def test_search_code_matches_content_and_path():
    hits = search_code(FILE_MAP, "getenv")
    assert [h["path"] for h in hits] == ["src/app.py"]
    assert "getenv" in hits[0]["snippet"]
    assert [h["path"] for h in search_code(FILE_MAP, "readme")] == ["README.md"]


def test_run_tool_dispatch_and_unknown_tool():
    assert run_tool(FILE_MAP, "get_file", {"path": "README.md"})["found"] is True
    with pytest.raises(ValueError, match="Unknown tool"):
        run_tool(FILE_MAP, "delete_repo", {})
