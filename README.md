# citecheck

[![PyPI](https://img.shields.io/pypi/v/astropunch-citecheck)](https://pypi.org/project/astropunch-citecheck/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://github.com/eugenelim9/citecheck/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/eugenelim9/citecheck/blob/main/LICENSE)
[![CI](https://github.com/eugenelim9/citecheck/actions/workflows/ci.yml/badge.svg)](https://github.com/eugenelim9/citecheck/actions/workflows/ci.yml)
[![citecheck MCP server](https://glama.ai/mcp/servers/eugenelim9/citecheck/badges/score.svg)](https://glama.ai/mcp/servers/eugenelim9/citecheck)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-eugenelim9-citecheck-3cc05f4a/badge.svg)](https://www.tensorblock.co/mcp/servers/github-eugenelim9-citecheck-3cc05f4a)


Check whether the page an AI agent cited actually contains the quoted text. A dependency-free Python CLI and stdio MCP server.

It is an evidence-presence check, **not** a fact checker, source-quality evaluator, or truth score. A match does not mean a claim is true. A miss does not mean a claim is false.

## 30-second start

Python 3.10+, no third-party dependencies. On PyPI as `astropunch-citecheck` (`uvx astropunch-citecheck` or `pip install astropunch-citecheck`), or install from a clone:

```sh
git clone https://github.com/eugenelim9/citecheck && cd citecheck
python -m pip install .
echo '{"citations":[{"url":"https://www.rfc-editor.org/rfc/rfc2606.txt","excerpt":"a few top level domain names are reserved"}]}' | citecheck
```

**As an MCP server, no install step** (needs [uv](https://docs.astral.sh/uv/)). `uvx astropunch-citecheck` starts the stdio server:

```sh
claude mcp add citecheck -- uvx astropunch-citecheck
```

Other clients (Claude Desktop, Cursor, `.mcp.json`):

```json
{ "mcpServers": { "citecheck": { "command": "uvx", "args": ["astropunch-citecheck"] } } }
```

You get one JSON result per citation with a `verdict` (`supported`, `unsupported`, `unverifiable`, `unreachable`), HTTP status, redirects and match flag. Needs network access; the verdict depends on the live page. Saved real runs are in [`examples/`](https://github.com/eugenelim9/citecheck/tree/main/examples).

**PDFs (optional):** `pip install 'astropunch-citecheck[pdf]'` (adds the pure-Python `pypdf`; `uvx --with pypdf astropunch-citecheck` for the MCP server). A cited URL that serves a PDF (by `Content-Type` or `%PDF-` header) is then text-extracted and matched like any page, with the same exact-number and negation guards. Without the extra, a PDF URL gets verdict `unverifiable` with an install hint. Scanned/image-only, encrypted or corrupt PDFs are `unverifiable` too (no OCR); the 1 MB response cap still applies (`max_bytes=` to raise it). Text layout can split or hyphenate words, so a miss on a PDF is weaker evidence than on HTML.

**Honest limits:** no JavaScript rendering, PDFs only with the optional `[pdf]` extra (text-layer PDFs, no OCR), no logins, text matching only (similarity matching can false-match or miss), robots.txt is honoured, and DNS rebinding is a disclosed residual risk. Details under [Limits and security](#limits-and-security).

## Demo: three ways an agent mis-quotes a page

Four citations an agent might write about RFC 2606. One quote is real. The others change a digit (`1591` to `1951`), add a "not", or invent the sentence. All four point at a page that loads fine (HTTP 200), so a link checker passes them; citecheck finds only the real quote.

![citecheck demo: one real quote supported; a changed digit, an added "not" and an invented sentence are unsupported, all on an HTTP 200 page](https://raw.githubusercontent.com/eugenelim9/citecheck/main/docs/demo/demo.gif)

Rendered from a real run of 0.1.2 ([`docs/demo/transcript.txt`](https://github.com/eugenelim9/citecheck/blob/main/docs/demo/transcript.txt), 2026-12-14 UTC) with the JSON trimmed to the verdict. Reproduce it with `bash docs/demo/run_demo.sh` (needs network). On the same input, 0.1.1 marks the changed-digit quote `supported` ([`docs/demo/pypi-0.1.1-output.json`](https://github.com/eugenelim9/citecheck/blob/main/docs/demo/pypi-0.1.1-output.json)); 0.1.2 requires numbers and negations to match exactly.

Guide: [How to verify an LLM's citations with a script](https://astropunch.shop/blog/verify-llm-citations-check-mcp-tool-drift/) (real output from both tools).

<!-- mcp-name: io.github.eugenelim9/citecheck -->

## Use in CI (GitHub Action)

Fail a pull request when a cited excerpt is not found on the cited page. Put citation JSON (same format as the CLI) in your repo and add:

```yaml
- uses: eugenelim9/citecheck@v0.1.2
  with:
    path: citations/*.json   # space-separated files or globs
    # fail-on: unsupported,unreachable   (default)
    # version: "==0.1.2"                 (default: latest)
```

Each run writes a job summary table and an error annotation per failing citation. The CLI itself exits 0 whenever it can read the input, so the action does the failing, based on the verdicts you list in `fail-on` (add `unverifiable` to be stricter). Full example: [`examples/ci/citecheck.yml`](examples/ci/citecheck.yml). Needs network access on the runner. Same limits as the CLI: evidence presence, not truth. This action and its tests were written with AI assistance (AI-assisted, human-reviewed before release).

## Verdicts

- `supported`: excerpt matched normalized page text (exact substring, or a ≥0.92 similarity against a same-length window of page text, accepted only if numbers and negations (not/no/never/n't…) match exactly; tag-boundary spacing around punctuation is normalized). This says nothing about whether the cited claim is true.
- `unsupported`: excerpt was not found. This does not prove a claim false; content may have changed, been truncated, or rendered in a form this tool cannot read.
- `unverifiable`: page was fetched but no excerpt was supplied, or the excerpt was not found and the page carries a paywall marker (a `paywall` class/id or "subscribe to continue"). A page that merely mentions the word "paywall" is judged normally, and a found excerpt is always `supported`.
- `unverifiable: blocked by robots.txt`: no page request is made. This is either a matching robots rule for the product token `citecheck`, or an unreachable `robots.txt` (HTTP 5xx or a network error). Matching is case-insensitive. `User-agent: citecheck`, `CiteCheck`, and `citecheck/0.1` all match; the version after `/` is ignored. `cite` and `citecheckbot` do not.
- `unreachable`: URL validation, DNS, network, HTTP, timeout, redirect, or size-cap errors. Inspect `error` for details.

Each result includes URL, HTTP status if available, redirects, content type, excerpt match, `excerpt_context` and error. `excerpt_context` is an optional string of at most 240 characters from the same normalized (lowercased, whitespace-collapsed) page text the matcher uses, with `…` marking truncation. For an exact match it is centred on the match; otherwise it is the closest candidate window from the similarity pass, so it can be present on `unsupported` results. It is `null` when there is no page text or nothing resembles the excerpt. Robots rules are fetched once per origin and cached for the life of this process (up to 256 origins; there is no 24-hour refresh and a 5xx disallow is not retried). A missing or refused `robots.txt` (HTTP 4xx, including 401, 403, and 404) is treated as no restrictions. HTTP 5xx and network errors are a complete disallow. This is not a substitute for legal or contractual review.

## Install

Python 3.10+ and no third-party runtime dependencies. From this repository:

```sh
python -m pip install .
```

That installs console scripts `citecheck`, `citecheck-mcp`, and `astropunch-citecheck` (the last one starts the MCP server, so `uvx astropunch-citecheck` launches it). After install they are on `PATH`; the working directory does not need to be this repo.

Do not `pip install citecheck` for this tool. That PyPI name already belongs to an unrelated project. The distribution name is `astropunch-citecheck` (0.1.2 once released; 0.1.1 is on PyPI).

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

The CLI also accepts a bare array of citation objects. An empty array returns an
empty result. If the input is not a citations array or an object containing one,
the CLI writes a JSON error to stderr and exits with status 2.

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
      "excerpt_context": "the reported figure was 42 percent.",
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

Use only public HTTP(S) URLs; private and non-public address ranges are rejected by default. Each response is capped at 1 MB and each network operation (connect/read) times out after 8 seconds; there is no total per-request deadline, so a server that drips bytes can hold a request longer.

## MCP (stdio)

Launch `citecheck-mcp` (or `python -m citecheck.mcp_server` once the package is importable). Configure an MCP client to run that command over stdio. No special working directory is required after install. The tool is named `verify_citations`; its argument is the same `citations` array used by the CLI. MCP clients should use the standard initialize / tools/list / tools/call flow over newline-delimited JSON-RPC.

### Client config

Most MCP clients (Claude Desktop, Claude Code `.mcp.json`, Cursor) use the same `mcpServers` entry. After `pip install .`, add this ([`examples/mcp-client-config.json`](https://github.com/eugenelim9/citecheck/blob/main/examples/mcp-client-config.json)):

```json
{
  "mcpServers": {
    "citecheck": {
      "command": "citecheck-mcp",
      "args": []
    }
  }
}
```

If the command is not on the client's `PATH`, use the full path to the script, or `"command": "python", "args": ["-m", "citecheck.mcp_server"]` from the environment where you installed it. What is verified: CI starts this exact server over stdio and completes `initialize` and `tools/list` (see `tests/test_mcp_config_example.py`). The Claude Code and MCP Inspector setups below were run by their contributors; the other clients have not been tried here, so if the snippet needs a tweak for yours, please open an issue.

#### MCP Inspector

Save the JSON above as `citecheck.mcp.json`. With `citecheck-mcp` on your shell's `PATH`, use the
[MCP Inspector CLI](https://github.com/modelcontextprotocol/inspector/blob/main/clients/cli/README.md)
to check that the server starts and lists its tool:

```sh
npx @modelcontextprotocol/inspector --cli --config citecheck.mcp.json --server citecheck --method tools/list
```

Expect a tool named `verify_citations`. This lists the tool without checking
any URLs.

Example tool-call arguments:

```json
{"citations":[{"url":"https://example.org/report","excerpt":"The reported figure was 42 percent."}]}
```

The tool returns the same result object as the CLI, in `structuredContent` and as JSON text in `content`.

### Claude Code

From the project directory where you use Claude Code, activate the Python
environment where Citecheck is installed and run:

```sh
claude mcp add --scope local citecheck -- python -m citecheck.mcp_server
claude mcp list
```

The list should show `citecheck` as connected. Local scope applies to your
current project and is private to your user account.

## Limits and security

- Matching operates on a basic UTF-8-decoded response with simple tag/whitespace normalization. It does not execute JavaScript, handle authenticated pages, or establish quote provenance.
- A page may change between checks. Similarity matching can create false matches or misses; manually review important evidence.
- Robots policy is checked before retrieval. The product token is `citecheck` only; the `*` group applies only when no group names that token. Allow and Disallow use the longest matching pattern; if the lengths are equal, Allow wins. A `*` in a path matches any characters, and a final `$` anchors the end. Specificity is the pattern's length, not the expanded match. Path and query are compared literally: percent-encoded and decoded forms are not normalized to each other. `Crawl-delay` and `Request-rate` are ignored. `robots.txt` is read up to 500 KiB. Redirects follow the HTTP client default (more than five is possible); an unresolved redirect is treated as unavailable (allow). A robots redirect to a private address is refused and treated as unreachable (disallow). Server-side DNS rebinding remains a residual risk.
- SSRF defenses reject non-public IP destinations and revalidate redirects. DNS can change between validation and connection (DNS rebinding); this residual risk is disclosed. Do not expose an unrestricted network service to untrusted callers.
- Do not use this as legal, medical, financial, or safety-critical verification. Keep outbound activity authorized and respectful of site terms.
- `allow_private=True` exists only to support local fixture tests and is not exposed by the CLI or MCP interface.

## Glama listing

[![citecheck MCP server](https://glama.ai/mcp/servers/eugenelim9/citecheck/badges/score.svg)](https://glama.ai/mcp/servers/eugenelim9/citecheck)

Glama indexes this server: you can browse its tools, see its quality score and try it in [MCP Inspector](https://glama.ai/mcp/inspector) at https://glama.ai/mcp/servers/eugenelim9/citecheck.

## Tests

From the repository root (no install required):

```sh
python -m unittest discover
```

`tests` adds `src/` to `sys.path` so discovery imports this checkout.


---
Made by Astropunch (https://astropunch.shop). This project is AI-assisted: written and reviewed by an AI agent team with human oversight. Independent; not affiliated with any registry or model vendor.

## Alternatives

*Written with AI assistance and reviewed by a human. Product names belong to their owners; we are not affiliated. Last checked: 2026-12-08. Other tools change; verify on their sites.*

**Short answer.** citecheck answers one narrow question: *does the page an agent cited actually contain the quoted text?* It is not a fact checker. If you need to know whether a claim is **true**, or whether a source is **good**, use a different tool or a human.

| | citecheck | Fact-check / claim-verification tools | LLM-judge citation checkers |
|---|---|---|---|
| Question answered | Is this excerpt on that URL? | Is this claim true? | Does the source support the claim (a model's judgment)? |
| Method | Deterministic text match (exact + similarity threshold) | Varies | Often a second LLM call; some combine a deterministic quote matcher with an LLM judge (e.g. VeriQuote) |
| Needs an LLM/API key | No | Often | Often |
| Runs | Local CLI + stdio MCP | Varies | Local or hosted |
| Handles JS pages, logins | No | Varies | Varies |
| Verdicts | supported / unsupported / unverifiable / unreachable | Varies | Varies |

### Why a deterministic match
A model-based checker can be wrong in the same ways as the model it checks. A plain text match is predictable and auditable, but it cannot judge meaning: a **match does not mean the claim is true; a miss does not mean it is false** (paywalls and JS rendering are misses).

### When not to use citecheck
Paraphrase checking, truth scoring, OCR of scanned PDFs, JS-rendered sites, authenticated pages.

### Honest limits
Honours robots.txt; DNS rebinding is a disclosed residual risk; similarity matching can false-match or miss. Each URL is fetched once per run (every excerpt on it reuses the page), and page requests to the same host are spaced at least 1 s apart (`MIN_HOST_INTERVAL`; override with `min_host_interval=` in `verify_citations`). Some hosts (e.g. court sites) still block after a few requests: HTTP 403/429 is reported as `unreachable` with error `blocked or rate-limited (HTTP 403)`, never as `unsupported`, so retry later or from a different network.
