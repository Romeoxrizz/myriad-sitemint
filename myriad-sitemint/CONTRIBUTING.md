# Contributing to MYRIAD SITEMINT

Thanks for helping improve SITEMINT. Contributions of all sizes are welcome: new rules, better explanations, analyzer fixes, UI improvements, tests and docs.

## Ground rules

- Be respectful and follow the [Code of Conduct](CODE_OF_CONDUCT.md).
- Keep changes focused. One pull request should do one thing.
- Never add steps that bypass robots.txt, authentication, CAPTCHAs or access controls.
- Never add `--bypass-audit`-style shortcuts, fabricated metrics or fake UI data.
- AI features must stay optional. The platform must work fully with no AI key.
- Do not add a new dependency when the standard library or an existing dependency is enough. Discuss it in an issue first if a dependency is needed.

## Ways to contribute

- **Report a bug**: open a bug report with the URL pattern (do not include private URLs), scan settings, expected result and actual result. Attach a JSON report if useful.
- **Suggest a rule**: describe what is wrong, why it matters, which pages it affects, how to fix it, and its severity/impact/fix difficulty.
- **Improve the UI or docs**: small, clear improvements are welcome.
- **Report a security problem**: follow [SECURITY.md](SECURITY.md), not a public issue.

## Development setup

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

## Before you open a pull request

Run the checks that match your change:

```bash
# Backend tests (from repo root)
backend/.venv/bin/python -m pytest -q

# Frontend
cd frontend
npm run lint
npm run typecheck
npm test
npm run build
```

If you changed the UI or the scan flow, also run the end-to-end smoke tests with the backend running:

```bash
cd frontend
E2E_NO_SERVER=1 npx playwright test
```

## Adding a new rule

1. Add the rule to `backend/app/rules.py` using `_r(Rule(...))`. Keep the ID namespaced (`seo-`, `perf-`, `a11y-`, `sec-`, `tech-`).
2. Emit the finding from the right module in `backend/app/analyzers/`.
3. Add a test in `tests/backend/test_analyzers.py` (or `test_crawler.py`).
4. Make sure the rule is honest: measured facts only, clear evidence, plain-language why and a concrete fix.

## Commit messages and pull requests

- Write short sentences that say **why** the change exists.
- Fill in the pull request template: what changed, how you tested it, screenshots for UI changes.
- Link the related issue.

## License

By contributing you agree that your contributions are licensed under the MIT License.
