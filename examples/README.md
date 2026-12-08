# Worked examples

Real CLI runs on 2026-12-07. Command for each folder:

```sh
PYTHONPATH=src python -m citecheck examples/<folder>/input.json
```

Saved `output.json` is the process stdout. `run.txt` records the exit code. These runs check excerpt presence only. They are not truth scores.

| Folder | Page | Verdict | HTTP |
|---|---|---|---|
| `01-mcp-registry-preview` | MCP Registry quickstart | `supported` | 200 |
| `02-rfc2606-reserved-names` | RFC 2606 plain text | `supported` | 200 |
| `03-iana-example-domains` | IANA example-domains page | `unsupported` | 200 |

`unsupported` means the excerpt was not found in the retrieved text. It does not mean the sentence is false. The IANA page was fetched; that particular excerpt was absent.

Note: the saved `output.json` files predate the optional `excerpt_context` field and were not regenerated; current runs add it next to `excerpt_match`.

Not saved as a listing example: `example.com` failed in this environment with a local certificate error, and the English Wikipedia Python page returned HTTP 200 but exceeded the 1 MB response cap (`unreachable`).
