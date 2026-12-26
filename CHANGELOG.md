# Changelog

All notable changes to this project. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project follows
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-26

First release: a tool-using bank support agent that can't move money on its own.

### Added
- Bank with policy enforced in code (ownership, eligibility, idempotency, amount limits), guarded tools and an audit log; credits are requests that only a human reviewer can approve (#2).
- Tool-calling agent loop, 30 evaluation scenarios checked on the bank's final state, a do-nothing baseline and model comparison (#4).
- False-claim metric: replies that report actions no tool result confirms (#8).
- Workflow tools: code runs the dispute steps, the model decides whether and for which charge (#18).
- Wrong-charge metric, and grounding: the agent may act only on ids it looked up in the same conversation (#20).
- Results for four evaluations on `qwen2.5:7b` and `llama3.2:3b` (#6, #12, #16, #22). Best: 70% task success vs 33% for the baseline; no money moved without a human in any of 240 agent conversations.
- Project website (#24).

### Fixed
- Tool gaps found by the first evaluation: a `list_cards` tool, a 180-day history default, and errors that say how to recover (#10).
- An example id in a tool description that models copied, which caused 8 wrong-charge disputes; now 0 (#20).

[Unreleased]: https://github.com/Enoch-Nemili/dispute-agent/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Enoch-Nemili/dispute-agent/releases/tag/v0.1.0
