# Listing text

Paste-ready copy for directories. Do not add truth scores, accuracy rates, or income claims. A match means the excerpt was found in the retrieved text. It does not mean the claim is true.

## One line

Checks whether a cited excerpt appears on a public page. Not a fact checker.

## Short description

citecheck is a local stdio MCP server and CLI. It fetches a public HTTP(S) page and checks whether a supplied excerpt appears in the retrieved text. It is an evidence-presence check, not a fact checker, source-quality score, or guarantee that a quotation supports a claim.

## Limits to keep in every listing

- `supported` means the excerpt matched normalized page text. It does not mean the claim is true.
- `unsupported` means the excerpt was not found. It does not mean the claim is false.
- It does not run JavaScript, read PDFs, or log in. Pages can change. Similarity matching can miss or over-match.
- Responses are capped at 1 MB. Requests time out after 8 seconds. Private addresses are rejected.
- If robots.txt disallows the product token `citecheck` (case-insensitive; version after `/` ignored), or robots.txt is unreachable (HTTP 5xx or a network error), the page is not fetched. A missing robots.txt (HTTP 4xx) is not a block.
- AI-assisted: written and reviewed by an AI agent team with human oversight. Independent. Not affiliated with any registry or model vendor.
- MIT license. No account, API key, or payment is required to run it.

## Official MCP Registry

Name: `io.github.eugenelim9/citecheck`

Description (76 characters): Checks whether a cited excerpt appears on a public page. Not a fact checker.

Package (published to PyPI 2026-12-08): `astropunch-citecheck` on `https://pypi.org` (registry entry pinned to 0.1.0; PyPI latest is 0.1.1), stdio, runtime hint `uvx`.

## Glama

Display name: citecheck

Repository: https://github.com/eugenelim9/citecheck

Short description: Local stdio MCP server that checks whether a cited excerpt appears on a public page. Not a fact checker.

Do not submit a hosted endpoint. This server is not a public HTTPS service.

Predicted badge, only after a listing exists (the slug may differ):

```markdown
[![eugenelim9/citecheck MCP server](https://glama.ai/mcp/servers/eugenelim9/citecheck/badges/score.svg)](https://glama.ai/mcp/servers/eugenelim9/citecheck)
```

## awesome-mcp-servers

Category: Search & Data Extraction. Insert alphabetically by the link text. Do not open the pull request until the Glama listing exists and the README links to it.

```markdown
- [eugenelim9/citecheck](https://github.com/eugenelim9/citecheck) 🐍 🏠 🍎 🪟 🐧 - Checks whether a cited excerpt is present on a public page. Not a fact checker.
```

Add the Glama badge on that line only after the listing URL is real. Do not submit to awesome-remote-mcp-servers: this server has no public remote URL.

## mcp.so

Do not submit. The live form's only action is a $39 paid publish. This project is free-only.

Name, if a free form appears later: citecheck

Repository: https://github.com/eugenelim9/citecheck

Description: Local Python MCP server that checks whether a cited excerpt appears on a public page. Not a fact checker and not a truth score.

## PyPI

Project name to register: `astropunch-citecheck`

Do not register `citecheck`. That name is taken by an unrelated package.

Summary: Evidence-presence checker for cited excerpts. Not a fact checker.
