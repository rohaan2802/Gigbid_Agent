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

After `pip install -e .` you can also run the console script:

```bash
gigbid-portfolio-mcp
```

### Published Portfolio MCP (same repo: Gigbid_Agent)

The portfolio server is part of https://github.com/rohaan2802/Gigbid_Agent — **not** a separate GitHub repo.

| How | Command |
|-----|---------|
| Local (preferred for graders) | `python -m mcp_servers.portfolio.server` |
| Console script | `gigbid-portfolio-mcp` |
| Optional uvx | `uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp` |

**Why mention uvx?** It lets a reviewer run the MCP stdio server in one line without cloning. It is **optional** — the local module path is enough. Settings UI shows the same commands.
