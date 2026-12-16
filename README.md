# KSL - Knowledge Source Layer

> **SSL tells you a connection is secure. KSL tells you a source is fresh and maintained.**

KSL is an open, non-profit, community project that measures whether a web page is **alive and maintained**, or **stale and abandoned**, and explains why.

Abandoned pages full of broken links, old prices and outdated facts still rank in search engines and still get pulled into AI answers. KSL gives people, browsers and AI tools an **open, transparent signal** to tell the difference.

> Status: **early prototype (v0.1)**. Everything here is open for discussion.

---

## What KSL is (and isn't)

- **Not anti-AI.** A well-maintained AI-assisted site is fine. A human-written page from 2014 with dead links and wrong prices is not.
- **Not "new = good".** An old tutorial that is still correct should score well. KSL measures *maintenance and accuracy*, not age.
- **Not secret.** Every score comes with its reasons, and the scoring code is open for anyone to check.
- **Not for sale.** Nobody can pay to raise a score. KSL is a non-profit community project.

## Try it

```bash
git clone https://github.com/mstfylmz/getksl.org.git
cd getksl.org
pip install -e .

ksl scan https://example.com/some-page
ksl scan https://example.com/some-page --json
```

Example output:

```
KSL scan: https://example.com/best-laptops
  Score: 0/100  (STALE)
   -25  last updated 2019-03-01 (7.8 years ago, from meta article:modified_time)
   -25  2 of 3 checked links are broken (67%)
   -20  title targets an old year (2019)
   -10  footer copyright ends in 2019
    -5  noticeable ads/affiliate links (3)
    -5  no contact or about page found
  Automated measurement, not a judgement of the site's owners.
```

No dependencies: only the Python standard library.

### Web interface

```bash
ksl serve
# open http://127.0.0.1:8137
```

Paste an address, and KSL shows the score as an inspection tag with every reason behind it. The interface runs only on your own computer (127.0.0.1), because a web page alone can't fetch other sites. You can also open `http://127.0.0.1:8137/?url=example.com` to check a page directly.

## What v0.1 checks

| Signal | Why it matters |
|---|---|
| HTTP status | Dead pages |
| HTTPS | Basic maintenance |
| Last modified date (meta, JSON-LD, `<time>`, HTTP header) | How long since anyone touched it |
| Old year in the title ("Best X 2019") | Classic stale SEO page |
| Footer copyright year | Abandoned templates |
| Broken links (sample) | Nobody is maintaining it |
| Ads and affiliate link density | Content farms |
| Very little text | Thin pages |
| Contact / about page | Someone is accountable |

Levels: **FRESH** (75–100), **AGING** (50–74), **STALE** (0–49).
See [`docs/SPEC.md`](docs/SPEC.md) for the full draft and planned signals.

## Who is it for?

- **AI and RAG developers** who want to filter stale sources before they reach a model.
- **People** who want to skip abandoned pages in search results (browser extension planned).
- **Site owners** who want to show their site is maintained, and see what to fix.

## Principles

1. **Measure, don't copy.** KSL stores measurements and fingerprints, not copies of pages, and no personal data. See [`docs/DATA-POLICY.md`](docs/DATA-POLICY.md).
2. **Be a polite crawler.** KSLBot respects `robots.txt`, identifies itself and crawls slowly. See [`docs/KSLBOT.md`](docs/KSLBOT.md).
3. **Explain every score.** A number without reasons is not allowed.
4. **Run at near-zero cost.** Scoring runs on the user's machine; shared data lives in this repo.

## Roadmap

See [`ROADMAP.md`](ROADMAP.md). Next up: change history via the Wayback Machine, duplicate-content detection, a shared stale-site list, a browser extension, and a `ksl.json` file that maintained sites can publish.

## Get involved

KSL is built by volunteers, and we need developers (Python, JavaScript), people who know search and SEO, designers, translators and testers.
Start with [`CONTRIBUTING.md`](CONTRIBUTING.md) and the issues labeled `good first issue`.

## Türkçe

KSL (Knowledge Source Layer, "Bilgi Kaynağı Katmanı"), bir web sayfasının güncel ve bakımlı mı yoksa bayat ve terk edilmiş mi olduğunu ölçen, kâr amacı gütmeyen, açık kaynak bir topluluk projesidir. Her puan sebepleriyle birlikte gösterilir. Katkılarınızı bekliyoruz!

## License

[AGPL-3.0](LICENSE). Anyone can use, study and improve KSL. If you run a modified version as a service, you must share your changes too.
