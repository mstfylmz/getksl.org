# KSLBot

If you see `KSLBot` in your server logs, someone used the open-source KSL tool to check how fresh a page on your site is.

User agent: `KSLBot/<version> (+https://github.com/mstfylmz/getksl.org)`

## What it does
- Reads `robots.txt` first and **does not scan pages it disallows**.
- Fetches the page and a small sample of the links on it (25 by default) with HEAD requests.
- Keeps only measurements (see [DATA-POLICY.md](DATA-POLICY.md)), not copies of your content.

## Block KSLBot
```
User-agent: KSLBot
Disallow: /
```

## Questions or problems
Open an issue at https://github.com/mstfylmz/getksl.org/issues.
