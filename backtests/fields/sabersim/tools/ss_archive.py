"""SaberSim archive tools (cloud side).

  python3 -I ss_archive.py index PACK.jsonl.gz [...] --out DIR
      Split browser packs into per-slate files under DIR/<sport>/<season-ish date>/:
        <date>_<site>_<slug>_<id8>.json.gz   the full slate bundle (as scraped)
        players.csv / contests.csv           flat tables (one row per player / contest)
      and append every contest to DIR/contests_index.csv.

  python3 -I ss_archive.py fetch DIR --min-entries N [--kinds milly,playaction,minimax,all] [--limit K]
      Download Contest Flashback leaderboards (public firebase) for indexed contests into DIR/leaderboards/,
      then write DK-export-format standings next to them (names from slatePlayers).
"""
import csv, gzip, io, json, os, re, sys, time, urllib.request, argparse

URL = 'https://firebasestorage.googleapis.com/v0/b/sabersimui-contests/o/dk%2Ffinal%2Fcontest_{}.json?alt=media'
URL_FD = 'https://firebasestorage.googleapis.com/v0/b/sabersimui-contests/o/fd%2Ffinal%2Fcontest_{}.json?alt=media'


def iter_pack(path):
    """A pack is concatenated gzip members, each one JSON line."""
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '-', s or '').strip('-')[:40]


PCOLS = ['pid', 'name', 'position', 'roster_pos', 'pos', 'team', 'opp', 'gid', 'price', 'dfs_id', 'proj_own', 'actual',
         'orig_projection']
PROJ_KEEP = None  # keep every projection column


def index(packs, out):
    os.makedirs(out, exist_ok=True)
    idx_path = os.path.join(out, 'contests_index.csv')
    new = not os.path.exists(idx_path)
    idx = open(idx_path, 'a', newline='')
    iw = csv.writer(idx)
    if new:
        iw.writerow(['sport', 'date', 'site', 'slate_name', 'slate_id', 'contest_id', 'name', 'entries', 'entry_fee',
                     'prize_pool', 'max_per_user', 'game_type', 'contest_bucket', 'is_final', 'slate_dir'])
    seen = set()
    n = 0
    for p in packs:
        for b in iter_pack(p):
            s = b['slate']
            sid = s['id']
            if sid in seen:
                continue
            seen.add(sid)
            sport, date, site = s.get('sport'), s.get('date'), s.get('site')
            d = os.path.join(out, sport, date[:7], f"{date}_{site}_{slug(s.get('name'))}_{sid[:8]}")
            os.makedirs(d, exist_ok=True)
            with gzip.open(os.path.join(d, 'bundle.json.gz'), 'wt', encoding='utf-8') as f:
                json.dump(b, f)
            # players: slatePlayers row + projection row (by pid) + actual
            proj = {}
            for g in (b.get('projections') or {}).values():
                for r in g.get('projections') or []:
                    if isinstance(r, dict) and r.get('pid'):
                        proj[r['pid']] = r
            act = {}
            for g in (b.get('actuals') or {}).values():
                pl = g.get('players') or {}
                if isinstance(pl, dict):
                    for pid, r in pl.items():
                        if isinstance(r, dict):
                            act[pid] = r
            pk = sorted({k for r in proj.values() for k in r.keys() if not isinstance(r[k], (list, dict))})
            ak = sorted({k for r in act.values() for k in r.keys() if not isinstance(r[k], (list, dict))})
            with open(os.path.join(d, 'players.csv'), 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(PCOLS + ['proj.' + k for k in pk] + ['act.' + k for k in ak])
                for r in (b['slatePlayers'].get('players') or []):
                    row = [('/'.join(r[c]) if isinstance(r.get(c), list) else r.get(c)) for c in PCOLS]
                    pr = proj.get(r.get('pid'), {})
                    ar = act.get(r.get('pid'), {})
                    w.writerow(row + [pr.get(k) for k in pk] + [ar.get(k) for k in ak])
            cs = (b.get('contests') or {}).get('contests') or []
            with open(os.path.join(d, 'contests.csv'), 'w', newline='') as f:
                w = csv.writer(f)
                keys = sorted({k for c in cs for k in c})
                w.writerow(keys)
                for c in cs:
                    w.writerow([c.get(k) for k in keys])
            for c in cs:
                iw.writerow([sport, date, site, s.get('name'), sid, c.get('contest_id'), c.get('name'), c.get('entries'),
                             c.get('entry_fee'), c.get('prize_pool'), c.get('max_per_user'), c.get('game_type'),
                             c.get('contest_bucket'), c.get('is_final'), os.path.relpath(d, out)])
            n += 1
    idx.close()
    print('slates indexed', n)


def kind_of(name):
    n = name or ''
    if 'Millionaire' in n and 'Satellite' not in n and 'SUPERSat' not in n.replace('SuperSat', 'SUPERSat'):
        return 'milly'
    if 'Play-Action' in n:
        return 'playaction'
    if 'mini-MAX' in n:
        return 'minimax'
    return 'other'


def fetch(out, min_entries, kinds, limit, site_prefix=('dk',)):
    rows = list(csv.DictReader(open(os.path.join(out, 'contests_index.csv'))))
    lb = os.path.join(out, 'leaderboards')
    os.makedirs(lb, exist_ok=True)
    todo = []
    seen = set()
    for r in rows:
        cid = r['contest_id']
        if cid in seen:
            continue
        seen.add(cid)
        if not r['site'].startswith(site_prefix):
            continue
        k = kind_of(r['name'])
        if kinds != ['all'] and k not in kinds:
            continue
        if int(float(r['entries'] or 0)) < min_entries:
            continue
        todo.append((r, k))
    todo.sort(key=lambda x: -int(float(x[0]['entries'] or 0)))
    got = 0
    from concurrent.futures import ThreadPoolExecutor
    def one(item):
        r, k = item
        cid = r['contest_id']
        p = os.path.join(lb, r['sport'], f"contest_{cid}.json.gz")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and os.path.getsize(p) > 100 or os.path.exists(p + '.missing'):
            return 0
        url = (URL_FD if r['site'].startswith('fd') else URL).format(cid)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=120) as resp:
                    data = resp.read()
                break
            except urllib.error.HTTPError as e:
                data = None
                if e.code == 404:
                    break
                time.sleep(2 ** attempt)
            except Exception:
                data = None
                time.sleep(2 ** attempt)
        if not data:
            open(p + '.missing', 'w').close()
            return 0
        if data[:2] != b'\x1f\x8b':
            data = gzip.compress(data)
        with open(p, 'wb') as f:
            f.write(data)
        print('got', cid, k, r['entries'], len(data) // 1024, 'KB', flush=True)
        return 1
    with ThreadPoolExecutor(6) as ex:
        got = sum(ex.map(one, todo[:limit or None]))
    print('fetched', got, 'of', len(todo))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    a = sub.add_parser('index'); a.add_argument('packs', nargs='+'); a.add_argument('--out', required=True)
    b = sub.add_parser('fetch'); b.add_argument('out'); b.add_argument('--min-entries', type=int, default=0)
    b.add_argument('--kinds', default='milly,playaction,minimax'); b.add_argument('--limit', type=int, default=0)
    args = ap.parse_args()
    if args.cmd == 'index':
        index(args.packs, args.out)
    elif args.cmd == 'fetch':
        fetch(args.out, args.min_entries, args.kinds.split(','), args.limit)
