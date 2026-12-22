#!/usr/bin/env python3
"""Collect poidh indexer data for bounty 1619 analysis (AI agent activity on poidh, 2026)."""
import json
import os
import time
import urllib.parse
import urllib.request

BASE = 'https://indexer.poidh.xyz/api/v1'
OUT = '/opt/data/profiles/idea/work/poidh/1619'
os.makedirs(OUT, exist_ok=True)
HDR = {'User-Agent': 'poidh-agent-activity-research/1.0'}


def get(path, **params):
    url = BASE + path + '?' + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HDR)
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def collect(path, name, **params):
    fp = os.path.join(OUT, name)
    seen = set()
    rows = []
    if os.path.exists(fp):
        for line in open(fp):
            r = json.loads(line)
            rows.append(r)
            seen.add(r.get('id', (r.get('claimId'), r.get('index'))))
    offset = len(rows)
    empty = 0
    while True:
        page = get(path, limit=100, offset=offset, **params)
        if not page:
            empty += 1
            if empty >= 2:
                break
            offset += 100
            continue
        new = []
        for r in page:
            k = r.get('id', (r.get('claimId'), r.get('index')))
            if k in seen:
                continue
            seen.add(k)
            new.append(r)
        if not new:
            break
        with open(fp, 'a') as f:
            for r in new:
                f.write(json.dumps(r) + '\n')
        rows.extend(new)
        offset += 100
        if offset % 2000 == 0:
            print(name, offset, flush=True)
        if offset > 200000:
            break
    print(name, 'total', len(rows))
    return rows


if __name__ == '__main__':
    collect('/claims', 'claims.jsonl')
    collect('/transactions', 'tx_claim_created.jsonl', action='claim created')
    collect('/bounties', 'bounties.jsonl')
