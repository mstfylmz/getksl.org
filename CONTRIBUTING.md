# Contributing to KSL

Thanks for helping! KSL is a non-profit, volunteer-run project. Code, reviews, ideas, translations and test cases are all welcome.

## Ways to help
- **Report stale pages** that KSL scores wrongly (too high or too low). These are the most valuable test cases.
- **Improve signals:** pick an issue labeled `good first issue` or `help wanted`.
- **Review the spec:** [`docs/SPEC.md`](docs/SPEC.md), especially the open questions.
- **Translate** docs and add language support (Turkish dates, "iletişim" pages, etc.).

## Development setup
```bash
git clone https://github.com/mstfylmz/getksl.org.git
cd getksl.org
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```
Tests run against a local web server and need no internet.

## Pull requests
1. Open an issue first for big changes.
2. Branch: `git checkout -b feature/short-name`
3. Add tests. `pytest` must pass.
4. Keep PRs small. Explain *why*.

## Scoring changes (KEPs)
Changing signals or weights affects every score, so it goes through a **KSL Enhancement Proposal**: open an issue titled `KEP: <idea>` with the problem, the proposal, examples of pages it changes, and how it could be gamed. Discussion stays open at least 7 days.

## Rules
- Never add a way to pay for, buy or influence a score.
- Never store page copies or personal data (see [`docs/DATA-POLICY.md`](docs/DATA-POLICY.md)).
- Follow the [Code of Conduct](CODE_OF_CONDUCT.md).

By contributing you agree your work is licensed under AGPL-3.0.
