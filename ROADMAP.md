# Roadmap

## v0.1 - Prototype (now)
- [x] `ksl scan` CLI with explainable score
- [x] robots.txt support, polite user agent
- [x] Tests (offline, local server) and CI
- [x] Spec draft, data policy

## v0.2 - Better signals
- [ ] Change history from the Wayback Machine (detect fake "updated" dates)
- [ ] Duplicate-content fingerprints (SimHash)
- [ ] Site-level scan (sitemap, many pages)
- [ ] Turkish and other language support for date/contact detection

## v0.3 - Shared data
- [ ] Community stale-site list in this repo (JSON, via pull requests)
- [ ] Nightly re-checks with GitHub Actions
- [ ] Re-scan / dispute process for site owners

## v0.4 - Reach people and AI tools
- [ ] Browser extension: KSL badge next to search results
- [ ] Python/JS library for RAG pipelines ("drop stale sources")
- [ ] `/.well-known/ksl.json` for maintained sites (expiring declarations)

## v1.0
- [ ] Stable spec, independent review of scoring fairness
