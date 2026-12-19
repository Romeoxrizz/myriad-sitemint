# Pull request

## Summary

What changed and why? Link the related issue (`Closes #...`).

## Type of change

- [ ] Bug fix
- [ ] New rule or analyzer improvement
- [ ] Crawler / security change
- [ ] Frontend / UI change
- [ ] Reports / API change
- [ ] Documentation
- [ ] Tests / CI

## How I tested

List the checks you ran and what you saw:

- [ ] Backend: `python -m pytest -q`
- [ ] Frontend: `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`
- [ ] End-to-end: `npx playwright test` (if the scan flow or UI changed)

## Checklist

- [ ] The change is small and focused.
- [ ] New rules have evidence, why, recommendation, impact and fix difficulty, plus a test.
- [ ] No secrets, private URLs or database files are committed.
- [ ] The app still works with no AI key configured.
- [ ] No robots.txt bypass, intrusive testing or fabricated metrics were added.
- [ ] Screenshots are attached for visual changes.
- [ ] `CHANGELOG.md` is updated when useful.
