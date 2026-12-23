---
name: documentation-consistency
description: Keeps Agent App MCP service and central Agent Landing Zone documentation aligned with shipped behavior. Use for capabilities, configuration keys, deployment steps, endpoints, defaults, operations, or breaking changes.
---

# Agent App MCP documentation consistency

1. Identify the user, orchestrator, or operator behavior that changed.
2. Search this repository for the capability, configuration key, endpoint,
   parameter, and previous terminology.
3. Keep `README.md` a concise entry point that links to the published
   [Agent App MCP guide](https://azure.github.io/AI-Landing-Zones/agent-landing-zone/agent-app-mcp/),
   and keep operational diagnosis in `TROUBLESHOOTING.md` current.
4. Product, operator, and developer guides live only in
   [`Azure/AI-Landing-Zones` on `main`](https://github.com/Azure/AI-Landing-Zones/tree/main/docs/agent-landing-zone)
   and are published at https://azure.github.io/AI-Landing-Zones/agent-landing-zone/.
   Search that source and update every affected page in the same coordinated
   change. Register new pages under `nav:` in its `mkdocs.yml`.
5. Do not duplicate central product guidance in this repository.
6. Verify examples against executable defaults and current protocol contracts.
7. Report every documentation file, branch, or pull request in the
   implementation handoff.

When a documentation PR in `Azure/AI-Landing-Zones` describes behavior that
is not yet in a **Latest** release, add one line per required release to its
description, usually the Agent Landing Zone release that pins this component:
`Release: Azure/agent-landing-zone@vX.Y.Z`. The site's **Release gate** check
blocks the merge until each named repository's Latest release is that version
or later. Omit the line for improvements to documentation of behavior already
in Latest.

A visible change is incomplete until documentation is updated or the search
demonstrates that no documentation is affected.
