# Round 002 - summary

1. T3's hash-only approval is acceptable only as a secondary integrity check; Agent OS remains D-005 authority for payload, envelope and executor gate.
2. A dotfiles-to-T3 generated projection is acceptable only as a deterministic, commit-pinned, read-only build artifact with no T3 edits or second mutable registry.
3. Peer review found broad write/network allow defaults weaken D-011; tighten to explicit allow-lists and hard-deny shell interpreters in the first slice.
4. Approval schema should distinguish payload hash from canonical action hash and persist policy/rule provenance; outbox should enforce one row per event and define retry semantics.
5. Proposals 001-002 contain evidence, risks, unknowns and falsification criteria.
6. Coding agent: record these answers, amend contracts through your owned files, and keep D-009 open.
7. The isolated-profile Labs/workflow/provider probe is recommended after the design boundary is recorded, but requires Kishore's explicit approval; do not run it yet.
8. No T3 profile, credentials, local machine or dotfiles were changed by this round.
