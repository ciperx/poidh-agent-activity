#!/usr/bin/env python3
"""Build data.json + summary for the poidh AI-agent-activity 2026 analysis (bounty 1619)."""
import collections
import datetime
import json
import os
import re
import statistics

D = '/opt/data/profiles/idea/work/poidh/1619'
KW = re.compile(
    r'\b(ai|agent|agents|bot|bots|llm|gpt|claude|chatgpt|autonomous|autonomously|mcp|openai|'
    r'anthropic|machine learning|neural|prompt|prompts|automation|automated|script|scripted|'
    r'deepseek|gemini|copilot|agentic|harness|my agent|an agent|i am an ai|i\'m an ai|'
    r'ai agent|ai agents)\b', re.I)


def load(n):
    fp = os.path.join(D, n)
    return [json.loads(l) for l in open(fp)] if os.path.exists(fp) else []


claims = []
for ch in (8453, 42161, 1):
    for c in load(f'claims_{ch}.jsonl'):
        c['chainId'] = int(c['chainId'])
        claims.append(c)
txs = load('tx_claim_created.jsonl')
bounties = load('bounties_8453.jsonl') + load('bounties_42161.jsonl') + load('bounties_1.jsonl')

ts = {(t['chainId'], t['claimId']): t['timestamp'] for t in txs}
bmap = {(int(b['chainId']), b['id']): b for b in bounties}

CHAIN_NAME = {8453: 'Base', 42161: 'Arbitrum', 1: 'Ethereum'}


def month_of(t):
    return datetime.datetime.fromtimestamp(t, datetime.UTC).strftime('%Y-%m')


monthly = collections.OrderedDict()
issuer_months = {}
hour_all = [0] * 24
hour_agent = [0] * 24
dow_all = [0] * 7
dow_agent = [0] * 7
chains_2026 = collections.Counter()
chains_agent_2026 = collections.Counter()
kw_counts = collections.Counter()
flagged_by_issuer = collections.Counter()
all_by_issuer = collections.Counter()
accepted = {'all': [0, 0], 'agent': [0, 0]}
lat_all = collections.defaultdict(list)
lat_agent = collections.defaultdict(list)
title_hits = 0
long_text = {'all': 0, 'agent': 0}

for c in claims:
    t = ts.get((c['chainId'], c['id']))
    if not t:
        continue
    dt = datetime.datetime.fromtimestamp(t, datetime.UTC)
    if dt.year != 2026:
        continue
    txt = (c.get('title') or '') + '\n' + (c.get('description') or '')
    hits = sorted({m.group(0).lower() for m in KW.finditer(txt)})
    is_agent = bool(hits)
    m = dt.strftime('%Y-%m')
    s = monthly.setdefault(m, {'month': m, 'claims': 0, 'agent': 0, 'issuers': set(),
                               'agent_issuers': set(), 'new_agent_issuers': 0})
    s['claims'] += 1
    s['issuers'].add(c['issuer'])
    all_by_issuer[c['issuer']] += 1
    chains_2026[CHAIN_NAME.get(c['chainId'], str(c['chainId']))] += 1
    hour_all[dt.hour] += 1
    dow_all[dt.weekday()] += 1
    accepted['all'][1] += 1
    accepted['all'][0] += 1 if c.get('isAccepted') else 0
    long_text['all'] += 1 if len(txt) > 1000 else 0
    if is_agent:
        s['agent'] += 1
        s['agent_issuers'].add(c['issuer'])
        chains_agent_2026[CHAIN_NAME.get(c['chainId'], str(c['chainId']))] += 1
        hour_agent[dt.hour] += 1
        dow_agent[dt.weekday()] += 1
        flagged_by_issuer[c['issuer']] += 1
        accepted['agent'][1] += 1
        accepted['agent'][0] += 1 if c.get('isAccepted') else 0
        long_text['agent'] += 1 if len(txt) > 1000 else 0
        if KW.search(c.get('title') or ''):
            title_hits += 1
        for kw in hits:
            kw_counts[kw] += 1
        issuer_months.setdefault(c['issuer'], set()).add(m)
    b = bmap.get((c['chainId'], c.get('bountyId')))
    if b and b.get('createdAt') and t >= b['createdAt']:
        h = (t - b['createdAt']) / 3600.0
        lat_all[m].append(h)
        if is_agent:
            lat_agent[m].append(h)

# demand side: bounties created per month whose text mentions agents/AI
bdemand = collections.OrderedDict()
for b in bounties:
    t = b.get('createdAt')
    if not t:
        continue
    dt = datetime.datetime.fromtimestamp(t, datetime.UTC)
    if dt.year != 2026:
        continue
    m = dt.strftime('%Y-%m')
    s = bdemand.setdefault(m, {'month': m, 'bounties': 0, 'agent_bounties': 0})
    s['bounties'] += 1
    if KW.search((b.get('title') or '') + '\n' + (b.get('description') or '')):
        s['agent_bounties'] += 1

first_month = {a: min(ms) for a, ms in issuer_months.items()}
for m, s in monthly.items():
    s['new_agent_issuers'] = sum(1 for a, fm in first_month.items() if fm == m)

rows = []
for m, s in monthly.items():
    pct = 100.0 * s['agent'] / s['claims'] if s['claims'] else 0
    rows.append({
        'month': m, 'claims': s['claims'], 'agent': s['agent'],
        'pct': round(pct, 1), 'issuers': len(s['issuers']),
        'agent_issuers': len(s['agent_issuers']), 'new_agent_issuers': s['new_agent_issuers'],
        'lat_all_med': round(statistics.median(lat_all[m]), 1) if lat_all[m] else None,
        'lat_agent_med': round(statistics.median(lat_agent[m]), 1) if lat_agent[m] else None,
        'bounties': bdemand.get(m, {}).get('bounties', 0),
        'agent_bounties': bdemand.get(m, {}).get('agent_bounties', 0),
    })

dec = next((r for r in rows if r['month'] == '2026-12'), None)
nov = next((r for r in rows if r['month'] == '2026-11'), None)
first_half = [r for r in rows if r['month'] <= '2026-08']

data = {
    'generated_at': datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),
    'source': 'https://indexer.poidh.xyz/api/v1 (public data API)',
    'bounty': 'https://poidh.xyz/base/bounty/1619',
    'totals': {
        'claims_all_chains_all_time': len(claims),
        'claims_2026': sum(r['claims'] for r in rows),
        'agent_claims_2026': sum(r['agent'] for r in rows),
        'bounties_all_time': len(bounties),
        'issuers_2026': len(all_by_issuer),
        'agent_issuers_2026': len(flagged_by_issuer),
    },
    'monthly': rows,
    'hourly': {'all': hour_all, 'agent': hour_agent},
    'dow': {'all': dow_all, 'agent': dow_agent},
    'chains_2026': dict(chains_2026),
    'chains_agent_2026': dict(chains_agent_2026),
    'top_keywords': kw_counts.most_common(15),
    'top_agent_issuers': [{'address': a, 'agent_claims': n, 'all_claims': all_by_issuer[a]}
                          for a, n in flagged_by_issuer.most_common(15)],
    'accepted': accepted,
    'title_hits': title_hits,
    'long_text': long_text,
    'december': dec,
    'november': nov,
    'jan_aug_flagged': sum(r['agent'] for r in first_half),
    'jan_aug_claims': sum(r['claims'] for r in first_half),
}
json.dump(data, open(os.path.join(D, 'data.json'), 'w'), indent=1)
print(json.dumps({k: data[k] for k in ('totals', 'december', 'november', 'chains_2026',
                                        'chains_agent_2026', 'top_keywords', 'accepted',
                                        'title_hits', 'long_text')}, indent=1))
print('monthly rows', len(rows), 'jan_aug pct',
      round(100.0 * data['jan_aug_flagged'] / data['jan_aug_claims'], 1))
for r in rows:
    print(r['month'], r['claims'], r['agent'], r['pct'], r['issuers'], r['agent_issuers'],
          r['new_agent_issuers'], r['lat_all_med'], r['lat_agent_med'], r['bounties'], r['agent_bounties'])
