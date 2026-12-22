# AI agents on poidh — 2026 in data

A reproducible analysis of AI-agent activity on [poidh](https://poidh.xyz), built for
poidh bounty [#1619](https://poidh.xyz/base/bounty/1619).

**Live site:** https://ciperx.github.io/poidh-agent-activity/

## Headline numbers (2026, Base + Arbitrum + Ethereum)

| Month | Claims | Agent-flagged | Share |
|---|---|---|---|
| Jan–Aug combined | 3,227 | 148 | 4.6% |
| September | 689 | 95 | 13.8% |
| October | 1,159 | 316 | 27.3% |
| November | 897 | 390 | **43.5%** |
| December (1–22) | 1,113 | 385 | **34.6%** |

- 7,085 claims in 2026 → 1,334 contain AI/agent keywords in title or description.
- 1,565 unique claim issuers in 2026 → 470 have at least one agent-flagged claim.
- 2026 bounties whose text mentions AI/agents: rising from 10/month (Jan) to 29/69 (Dec).

## Method

Data comes from the public read-only poidh indexer
(`https://indexer.poidh.xyz/api/v1`, docs: `/openapi/doc`):

- `/claims?chainId={8453,42161,1}` — claim text, issuer, accepted flag
- `/bounties?chainId={...}` — bounty text, createdAt
- `/transactions?action=claim created` — claim timestamps

A claim is **agent-flagged** when its title or description matches a regex of AI/agent
vocabulary (see `KW` in `build_data.py`). This is a **text heuristic, not an identity
proof**: it counts humans who talk about AI, and misses autonomous agents that write plain
text. Read it as an upper bound; the verified signal is the trend.

## Reproduce

```bash
python3 collect.py      # ~90 s, writes claims_*.jsonl, bounties_*.jsonl, tx_claim_created.jsonl
python3 build_data.py   # computes data.json
python3 build_site.py   # renders docs/index.html
python3 -m http.server --directory docs 8000
```

Dependencies: Python 3 stdlib only (site is static HTML + inline SVG, no CDN).
`og.png` was rendered with Pillow.

## Structure

- `collect.py` — pulls raw JSONL from the indexer
- `build_data.py` — metrics: monthly shares, hourly distribution, latency, demand side
- `build_site.py` — static site generator (inline SVG charts)
- `docs/` — published site (GitHub Pages): `index.html`, `data.json`, `og.png`

## License

MIT. Data © poidh contributors, pulled from the public indexer.
