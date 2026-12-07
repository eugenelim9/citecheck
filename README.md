# citecheck

A dependency-free Python CLI and stdio MCP server that fetches cited web pages and checks whether a supplied excerpt appears in the retrieved text. It is an evidence-presence check, **not** a fact checker, source-quality evaluator, or truth score. A match does not mean a claim is true. A miss does not mean a claim is false.

<!-- mcp-name: io.github.eugenelim9/citecheck -->

## Verdicts

- `supported`: excerpt matched normalized page text (exact substring or a similarity threshold). This says nothing about whether the cited claim is true.
- `unsupported`: excerpt was not found. This does not prove a claim false; content may have changed, been truncated, or rendered in a form this tool cannot read.
- `unverifiable`: page was fetched but no excerpt was supplied, or page content appeared paywalled.
- `unverifiable: blocked by robots.txt`: the origin's robots policy disallows this URL for `citecheck/0.1`; no page request is made.
- `unreachable`: URL validation, DNS, network, HTTP, timeout, redirect, or size-cap errors. Inspect `error` for details.

Each result includes URL, HTTP status if available, redirects, content type, excerpt match and error. Robots rules are fetched once per origin and cached in-process (up to 256 origins). If `robots.txt` cannot be retrieved, citecheck currently proceeds; robots policy parsing is not a complete substitute for legal/contractual review.

## Install

Python 3.10+ and no third-party runtime dependencies. From this repository:

```sh
python -m pip install .
```

That installs console scripts `citecheck`, `citecheck-mcp`, and `astropunch-citecheck` (the last one starts the MCP server, so a future `uvx astropunch-citecheck` can launch it). After install they are on `PATH`; the working directory does not need to be this repo.

Do not `pip install citecheck` for this tool. That PyPI name already belongs to an unrelated project. The distribution name prepared here is `astropunch-citecheck`. It is not on PyPI yet.

From a checkout, without installing:

```sh
PYTHONPATH=src python -m citecheck input.json
PYTHONPATH=src python -m citecheck.mcp_server
```

## CLI

```sh
citecheck input.json
# or
citecheck < input.json
```

Input:

```json
{"citations":[{"url":"https://example.org/report","excerpt":"The reported figure was 42 percent."}]}
```

Output (illustrative schema; actual verdict depends on the live page):

```json
{
  "citations": [
    {
      "url": "https://example.org/report",
      "verdict": "supported",
      "http_status": 200,
      "redirects": [],
      "content_type": "text/html; charset=utf-8",
      "excerpt_match": true,
      "error": null
    }
  ],
  "limits": [
    "Excerpt presence is not claim truth.",
    "Unsupported means excerpt was not found, not that the claim is false.",
    "Robots policy is checked before retrieval; server-side DNS rebinding remains a residual risk."
  ]
}
```

Use only public HTTP(S) URLs; private and non-public address ranges are rejected by default. Each response is capped at 1 MB and requests time out after 8 seconds.

## MCP (stdio)

Launch `citecheck-mcp` (or `python -m citecheck.mcp_server` once the package is importable). Configure an MCP client to run that command over stdio. No special working directory is required after install. The tool is named `verify_citations`; its argument is the same `citations` array used by the CLI. MCP clients should use the standard initialize / tools/list / tools/call flow over newline-delimited JSON-RPC.

Example tool-call arguments:

```json
{"citations":[{"url":"https://example.org/report","excerpt":"The reported figure was 42 percent."}]}
```

The tool returns the same result object as the CLI, in `structuredContent` and as JSON text in `content`.

## Limits and security

- Matching operates on a basic UTF-8-decoded response with simple tag/whitespace normalization. It does not execute JavaScript, extract PDFs, handle authenticated pages, or establish quote provenance.
- A page may change between checks. Similarity matching can create false matches or misses; manually review important evidence.
- Robots policy is honored for successful robots fetches, with rules cached by origin for this process. If robots retrieval fails, the current implementation fails open.
- SSRF defenses reject non-public IP destinations and revalidate redirects. DNS can change between validation and connection (DNS rebinding); this residual risk is disclosed. Do not expose an unrestricted network service to untrusted callers.
- Do not use this as legal, medical, financial, or safety-critical verification. Keep outbound activity authorized and respectful of site terms.
- `allow_private=True` exists only to support local fixture tests and is not exposed by the CLI or MCP interface.

## Tests

From the repository root (no install required):

```sh
python -m unittest discover
```

`tests` adds `src/` to `sys.path` so discovery imports this checkout.


---
Made by Astropunch (https://astropunch.shop). This project is AI-assisted: written and reviewed by an AI agent team with human oversight. Independent; not affiliated with any registry or model vendor.
