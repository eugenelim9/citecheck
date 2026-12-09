# Listing checklist

Checked 2026-12-07. Nothing was submitted, published, or paid for. The PyPI name `citecheck` is already taken, so the prepared distribution name is `astropunch-citecheck`.[17][23]

Status marks: DONE, NEEDS-EUGENE, NEEDS-BROWSER-LOGIN. CLOSED means the destination is not accepting a submission, so a login will not finish it.

## Official MCP Registry

The quickstart steps are install the publisher, authenticate, and publish; they do not include a payment step. The registry is in preview and may change or reset data.[1]

| Step | Status |
|---|---|
| `server.json` for `io.github.eugenelim9/citecheck`, description 76 characters (limit 100), stdio package `astropunch-citecheck` 0.1.0 | DONE |
| `<!-- mcp-name: io.github.eugenelim9/citecheck -->` in README, required for PyPI ownership proof | DONE |
| Publish `astropunch-citecheck` 0.1.0 to PyPI first. The registry hosts metadata, not the package, and checks the README marker | DONE (PyPI /json 200) |
| `mcp-publisher login github` device flow at https://github.com/login/device, then `mcp-publisher publish` | DONE (published 2026-12-08; registry API search returns io.github.eugenelim9/citecheck 0.1.0) |

`mcp-publisher login github` cannot currently publish to an organization namespace.[3] Do not publish until the PyPI release exists; package validation will fail without the marker.[1][2]

## Glama

Open-source listing uses Add MCP Server with a GitHub URL, display name, and short description.[8] `glama.json` only names maintainers.[8][9] Claiming is described as free.[8] This server is stdio, so the official-registry hourly sync for Streamable HTTP endpoints does not apply.[8]

| Step | Status |
|---|---|
| `glama.json` with maintainer `eugenelim9` | DONE |
| Sign in and submit https://github.com/eugenelim9/citecheck | NEEDS-BROWSER-LOGIN |
| Claim `/admin` after the listing exists | NEEDS-BROWSER-LOGIN |
| Add the Glama badge to the README only after the listing URL is real | NEEDS-EUGENE |

No public terms page was found at `/terms`, `/legal`, or `/policies/terms`. Paid promotion prices were not confirmed from the page body in this run, so they are not listed here.

## Smithery

CLOSED. Accounts, API keys, and the CLI stopped on October 31, 2026.[10] Smithery remains a public non-proxied registry.[10] https://www.smithery.ai/new returned "Not found" on 2026-12-07 and showed that notice. A later direct fetch of the old publish-docs URL returned HTTP 404. No `smithery.yaml` was added.

## mcp.so

Do not submit. The live form's only button was "Pay and submit automatically" for a one-time $39 fee that skips review.[12] Terms say paid features are billed in advance.[13] A $39 payment is out of scope.

| Step | Status |
|---|---|
| Free submission | CLOSED |
| Paid $39 submission | Do not do. Would be NEEDS-EUGENE and a spend |

## PulseMCP

CLOSED for now. Submissions and listing changes are paused.[11] The submit page says to publish to the official MCP Registry and that PulseMCP will pick entries up when it reopens.[11]

## awesome-mcp-servers

`punkpeye/awesome-mcp-servers` is the list for a public GitHub repo you install and run.[14] Remote-only servers belong in `awesome-remote-mcp-servers`, which this project is not: it has no public MCP URL.[16]

Pull requests must include a Glama listing backlink, checked before merge.[14] The remote list also requires the PR author to have starred the repo.[16] Markers: Python, local, macOS, Windows, Linux.[15]

| Step | Status |
|---|---|
| Paste-ready README line | DONE |
| Glama listing and README backlink, required before merge: https://glama.ai/mcp/servers/eugenelim9/citecheck | DONE |
| Fork and open the pull request: https://github.com/punkpeye/awesome-mcp-servers/pull/22212 (combined PR for both servers, opened 2026-12-08) | OPEN |
| `awesome-remote-mcp-servers` | CLOSED for this server |

## PyPI

A verified email is required to register a project and upload a file.[18] Two-factor authentication is required on the account.[18] Trusted publishing needs a pending publisher configured in the account UI before the first release.[19][20] That does not reserve the name until the first publish.[20]

`citecheck` 0.3.0 is an unrelated project, "Run-time protection of citation chains," maintained by nathan.j.mcdougall since 2023.[17] `astropunch-citecheck` and `citecheck-mcp` both returned `{"message": "Not Found"}`.[23][24] The similar name was not used, because PyPI rejects names that are too easy to confuse with an existing project.[21][22]

| Step | Status |
|---|---|
| `pyproject.toml` name `astropunch-citecheck`, MIT, README marker, repository URL | DONE |
| Create the PyPI account, enable 2FA, add a pending GitHub trusted publisher for `eugenelim9/citecheck` | NEEDS-BROWSER-LOGIN |
| Upload 0.1.0 | NEEDS-EUGENE |
| No account was created and nothing was uploaded | DONE |

Acceptable use forbids impersonation, malware, and deceptive promotion.[21] The listing text does not claim income or a truth score.

## Ready without Eugene

- `server.json`, `glama.json`, `LISTING.md`, README ownership marker, and three real example runs in `examples/`.
- No registry account, PyPI release, pull request, or payment.

## Still blocked on Eugene

| Step | Status |
|---|---|
| PyPI account, 2FA, then publish `astropunch-citecheck` 0.1.0 | NEEDS-BROWSER-LOGIN |
| GitHub device login, then `mcp-publisher publish` | DONE |
| Glama sign-in, submit the repo, claim it, then add the badge | NEEDS-BROWSER-LOGIN |
| Fork `punkpeye/awesome-mcp-servers` and open one pull request after the Glama link exists | NEEDS-BROWSER-LOGIN |
| Smithery, mcp.so free form, and PulseMCP submit form | CLOSED |

## Sources

[1] https://modelcontextprotocol.io/registry/quickstart
    > "The MCP Registry is currently in preview."
    > "line (or HTML comment) in the package README"
    > "Breaking changes or data resets may occur before general availability."
[2] https://modelcontextprotocol.io/registry/package-types
    > "string in the package README (which becomes the package description on PyPI)."
[3] https://modelcontextprotocol.io/registry/authentication
    > "You must authenticate before publishing to the official MCP Registry."
    > "cannot currently publish to an organization namespace."
[8] https://glama.ai/mcp/faq
    > "Claiming is free and self-serve."
    > "file in your repository root only names the GitHub users allowed to maintain it"
    > "hourly schedule, without manual review."
[9] https://glama.ai/mcp/schemas/server.json
    > "GitHub usernames that have permission to maintain the server"
[10] https://www.smithery.ai/future
    > "Smithery accounts and API keys"
    > "The Smithery CLI and SDKs."
    > "October 31, 2026, we"
    > "remain as a public (non-proxied) MCP registry."
[11] https://www.pulsemcp.com/submit
    > "We are not accepting new MCP server or client submissions right now"
    > "we will pick it up automatically once we are back."
[12] https://mcp.so/submit
    > "A paid listing is a one-time $39 fee: it is published immediately without review"
[13] https://mcp.so/terms-of-service
    > "Paid features are billed in advance for the selected billing period."
[14] https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/CONTRIBUTING.md
    > "PRs must include a backlink to your https://glama.ai/mcp/servers MCP server listing."
    > "public GitHub repository — something you install and run yourself."
[15] https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/README.md
    > "TypeScript (or JavaScript) codebase"
[16] https://github.com/punkpeye/awesome-remote-mcp-servers/blob/main/CONTRIBUTING.md
    > "This list is for **remote** MCP servers: servers the provider hosts, that you connect to over a URL."
    > "PRs are not merged unless the account opening them has starred the repo."
[17] https://pypi.org/project/citecheck
    > "Run-time protection of citation chains"
[18] https://pypi.org/help
    > "Two-factor authentication is required on your PyPI account."
    > "The list of activities that require a verified email address is likely to grow over time."
[19] https://docs.pypi.org/trusted-publishers
    > "eliminates the need to use manually generated API tokens to authenticate with PyPI when publishing."
[20] https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc
    > "it is actually used to publish."
[21] https://policies.python.org/pypi.org/Acceptable-Use-Policy
    > "Using a deceptively similar username, organization name, or project name"
[22] https://docs.pypi.org/project-management/choosing-a-name
    > "The name is too similar to an existing project"
[23] https://pypi.org/pypi/astropunch-citecheck/json
    > "{"message": "Not Found"}"
[24] https://pypi.org/pypi/citecheck-mcp/json
    > "{"message": "Not Found"}"
