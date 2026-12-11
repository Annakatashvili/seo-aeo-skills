# Package brief

Fill this in for each package and give it to the sub-agent (or follow it yourself).

```
You are fixing one package of SEO/AEO findings in this repository.

Package: <name>
Findings (from findings.json):
- <check IDs> <title>
  Evidence: <live URLs / counts>
  Fix: <fix_prompt>
  Done when: <verify>

You may edit only: <files or folders>
Do not edit: <files owned by other packages>
Commands: lint <cmd> · test <cmd> · build <cmd> · preview <cmd>

Rules:
- Fix the template or generator, not individual pages, unless the finding is page-specific.
- Use only facts already on the site. If a value is missing (logo URL, phone, author bio), stop and ask; do not invent it.
- Do not commit, push or deploy. Do not touch files outside your list; if you need one, stop and say which and why.
- Keep the change minimal and readable. No new dependencies without asking.

Report back:
- Files changed and a one-line summary each
- Build and test results
- How you verified the done-state locally (the HTML you saw)
- Anything not done, and why
```
