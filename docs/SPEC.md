# KSL Specification - Draft v0.1

**KSL - Knowledge Source Layer.** Status: DRAFT, open for community review.

## 1. Goal

Give anyone a free, open and explainable signal of whether a web source is **fresh and maintained** or **stale and abandoned**.

### Principles
1. **Explainable:** every score lists the signals and points that produced it.
2. **Fair:** age alone is not a penalty. Maintenance and accuracy are what count.
3. **Not for sale:** scores cannot be bought or influenced by payment.
4. **Measure, don't copy:** store facts and fingerprints, not page copies or personal data.
5. **Polite:** respect `robots.txt`, identify the bot, crawl slowly.

## 2. Score

Each page starts at 100. Signals add or remove points. The result is clamped to 0–100.

| Level | Score |
|---|---|
| FRESH | 75–100 |
| AGING | 50–74 |
| STALE | 0–49 |

A score is always published together with its signals, the scan time and the KSL version that produced it.

## 3. Signals in v0.1

| ID | Rule | Points |
|---|---|---|
| `http_status` | Page returns 4xx/5xx | score = 0 |
| `https` | Not served over HTTPS | −10 |
| `last_modified` | Updated < 1.5 years ago | +5 |
| | 1.5–3 years | −5 |
| | 3–5 years | −15 |
| | > 5 years | −25 |
| | No date published | −5 |
| `title_year` | Title targets a year older than last year | −20 |
| `copyright_year` | Footer copyright ends 3+ years ago | −10 |
| `text_years` | Newest year in text is 4+ years old (only if no date published) | −10 |
| `broken_links` | ≥30% of sampled links broken | −25 |
| | 15–30% | −15 |
| | any broken | −5 |
| `ads` | > 15 ad/affiliate items per 1,000 words | −15 |
| | > 5 per 1,000 words | −5 |
| `thin_content` | < 150 words | −10 |
| `contact` | Contact/about page present | +5 |
| | Missing | −5 |

These weights are a starting point. Changing them requires a KEP (see CONTRIBUTING).

## 4. Planned signals

1. **Real change history:** compare Wayback Machine / Common Crawl snapshots to detect pages that never change, or fake "updated today" dates.
2. **Duplicate content:** SimHash/MinHash fingerprints to detect text copied across many sites.
3. **Mass-produced pages:** site-level publishing velocity and template detection.
4. **Expired domain reuse:** owner change plus topic change.
5. **Outdated facts:** extract dated claims (prices, versions, laws) and compare them with fresh, trusted sources.
6. **Community reports:** "this is outdated" reports, confirmed by checks or reviewers.

## 5. `ksl.json` (planned)

Maintained sites can publish `/.well-known/ksl.json`:

```json
{
  "ksl_version": "0.1",
  "maintainer": "Example Team",
  "contact": "https://example.com/contact",
  "reviewed_at": "2026-12-01",
  "review_interval_days": 90,
  "pages": { "/guides/*": { "reviewed_at": "2026-11-20", "status": "maintained" } }
}
```

Like Let's Encrypt certificates, a KSL declaration **expires** after `review_interval_days`. If the site doesn't renew it, it simply stops counting. Declarations are always cross-checked against measured signals, so a site can't claim freshness its pages don't show.

## 6. Shared stale-site list (planned)

A community-maintained list (JSON in this repo, like ad-block filter lists) of URLs with their latest score and evidence. Changes arrive via pull requests, so every addition is public and reviewable. Site owners can request a re-scan through an issue.

## 7. Open questions

1. How do we score pages that are old but still correct ("evergreen")?
2. What is the right broken-link sample size for big pages?
3. How do we stop sites from gaming dates?
4. Who reviews disputed scores, and how quickly?
5. Which language-specific signals are needed (Turkish, German...)?
