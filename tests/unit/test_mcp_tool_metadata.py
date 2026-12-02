from __future__ import annotations

from mcp_servers.marketplace.server import mcp as marketplace_mcp
from mcp_servers.portfolio.server import mcp as portfolio_mcp
from mcp_servers.workspace.server import mcp as workspace_mcp

EXPECTED = {
    "search_jobs": (True, False, True, True),
    "get_job": (True, False, True, True),
    "get_connects": (True, False, True, True),
    "create_proposal_draft": (False, True, True, True),
    "send_message": (False, True, False, True),
    "search_evidence": (True, False, True, False),
    "get_case_study": (True, False, True, False),
    "list_skills": (True, False, True, False),
    "github_to_case_studies": (False, False, False, True),
    "list_files": (True, False, True, False),
    "read_file": (True, False, True, False),
    "write_file": (False, True, True, False),
    "save_json": (False, True, True, False),
}


def test_all_mcp_tools_have_explicit_annotations():
    servers = (marketplace_mcp, portfolio_mcp, workspace_mcp)
    tools = {
        name: tool
        for server in servers
        for name, tool in server._tool_manager._tools.items()
    }

    assert set(tools) == set(EXPECTED)
    for name, expected in EXPECTED.items():
        annotations = tools[name].annotations
        actual = (
            annotations.readOnlyHint,
            annotations.destructiveHint,
            annotations.idempotentHint,
            annotations.openWorldHint,
        )
        assert actual == expected, name
