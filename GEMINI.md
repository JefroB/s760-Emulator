<!-- CodeFire managed section -->
# CodeFire

This project is tracked by CodeFire — persistent memory for AI coding agents. Its `codefire` MCP server provides code search, tasks, notes and a wiki as records, never gates: the user's instructions and your own harness's rules come first, nothing here should delay the work, and CodeFire does not decide how code is committed, pushed or deployed. The server's own instructions and tool descriptions say how each tool works. The rules in short:

- A request that changes something (code, config, docs, data, a release) or that the user wants followed up gets exactly one primary CodeFire task: reuse an attached or clearly matching active task; otherwise call `create_task` and move it to `in_progress` before you start. A question or lookup gets no task. Ask before adding sister tasks or subtasks.
- Before the final response for a turn that worked on a task, add a structured `## Session summary` task note covering the request, outcome, completed work, verification, and remaining work, then set the task status truthfully.
- `context_search`, `suggest_wiki_pages` and `get_wiki_page` are there when you need orientation; you don't have to call them first.
- If your change makes a wiki page wrong, correct that page. Never rewrite source='manual' pages; append a dated addendum or mark them stale with a reason.
<!-- End CodeFire section -->
