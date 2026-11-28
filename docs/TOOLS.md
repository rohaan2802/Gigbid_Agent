# Tools (MCP)

Three MCP servers (FastMCP) plus in-process `dispatch` fallbacks used by the API.

| Tool | Server | R/W | Auth / notes |
|------|--------|-----|----------------|
| `search_evidence` | portfolio | read | RAG over persona corpus |
| `get_case_study` | portfolio | read | Full markdown case study |
| `list_skills` | portfolio | read | Skill inventory |
| `github_to_case_studies` | portfolio | write* | **X3** GitHub → case studies (*writes local drafts) |
| `search_jobs` | marketplace | read | GigSim / port |
| `get_job` | marketplace | read | Job detail |
| `get_connects` | marketplace | read | Connects balance |
| `create_proposal_draft` | marketplace | write | `dry_run` default true; idempotency key |
| `send_message` | marketplace | write | `dry_run` default true; idempotency key |
| `workspace_list` / `workspace_read` / `workspace_write` | workspace | read/write | Sandboxed under `data/workspace/`; path-escape checks |

Annotations: read-only where appropriate; audit log in `data/mcp_audit.jsonl`.

## Run stdio servers

```bash
python -m mcp_servers.portfolio.server
python -m mcp_servers.marketplace.server
python -m mcp_servers.workspace.server
```

Publish path for portfolio MCP: document the same module entry in PyPI/`uvx` or Docker; local install is `pip install -e .` then the command above.
