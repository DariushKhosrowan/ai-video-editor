# CLAUDE.md

See [AGENTS.md](AGENTS.md). First step of every session: read [KNOWN-BUGS.md](KNOWN-BUGS.md).

**Work in phases, push after every phase:** Every AI agent must split its task into small phases before starting. After each phase: run the relevant tests, commit, and push to the remote branch (open a draft PR after the first phase). Never keep more than one phase of work unpushed. Sandboxes can reset or corrupt; unpushed work is lost work. (Full rule: [AGENTS.md](AGENTS.md) §0.)
