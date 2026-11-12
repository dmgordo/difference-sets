"""Small helpers for the difference-set JSON database (standard Python 3)."""
import json
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd

with open(Path(__file__).with_name('ds.json'), encoding='utf-8') as f:
    diffsets = json.load(f)
print(f'read {len(diffsets)} data items\n')

_KEY = re.compile(r'^DS\((\d+),(\d+),(\d+),\[([\d, ]+)\]\)$')

def _parse(D):
    match = _KEY.fullmatch(D)
    if not match:
        raise ValueError(f'Invalid difference-set key: {D}')
    v, k, lam = map(int, match.group(1, 2, 3))
    G = [int(x) for x in match.group(4).split(',')]
    return v, k, lam, G

def _key(v, k, lam, G):
    return f'DS({v},{k},{lam},{list(G)})'.replace(' ', '')

def get_status(D):
    return diffsets[D].get('status')

def get_comment(D):
    return diffsets[D].get('comment')

def num_sets(D):
    """D may be a database record or its key."""
    if isinstance(D, str):
        D = diffsets[D]
    return len(D.get('sets', []))

def get_v(D): return _parse(D)[0]
def get_k(D): return _parse(D)[1]
def get_lam(D): return _parse(D)[2]
def get_G(D): return _parse(D)[3]

def get_Grep(D):
    return [int(x) for x in diffsets[D].get('G_rep', get_G(D))]

def get_set(D, i):
    sets = diffsets[D].get('sets', [])
    if not 0 <= i < len(sets):
        print('error: no such set')
        return None
    return sets[i]

def get_ds(v, k, lam, G, i):
    name = _key(v, k, lam, G)
    if name not in diffsets:
        print(f'{name} not in database')
        return None
    record = diffsets[name]
    sets = record.get('sets', [])
    if not sets:
        print(f'no {name} difference sets in database')
        return None
    if not 0 <= i < len(sets):
        print(f'only {len(sets)} {name} difference sets in database')
        return None
    return [v, k, lam, get_Grep(name), sets[i]]

def get_ds_data(v, k, lam, G):
    name = _key(v, k, lam, G)
    if name not in diffsets:
        print(f'{name} not in database')
        return
    record = diffsets[name]
    count = num_sets(record)
    status = record.get('status')
    if status in ('All', 'Yes'):
        if status == 'All':
            if count==1:
                print(f'There is exactly {count} DS({v},{k},{lam}) in group {G}')
            else:
                print(f'There are exactly {count} DS({v},{k},{lam}) in group {G}')
        elif count:
            if count==1:
                print(f'There is at least {count} DS({v},{k},{lam}) in group {G}')
            else:
                print(f'There are at least {count} DS({v},{k},{lam}) in group {G}')
        else:
            print(f'There is at least one DS({v},{k},{lam}) in group {G}, but it is not in this dataset')
    elif status == 'No':
        print(f'No DS({v},{k},{lam}) exists in group {G}')
    elif status == 'Open':
        print(f'Existence of DS({v},{k},{lam}) in group {G} is open')
    if 'comment' in record:
        print(f'Reference: {record["comment"]}\n')
    if 'G_rep' in record:
        print(f'DS given as elements of {record["G_rep"]}')
    for i, ds in enumerate(record.get('sets', [])):
        if count > 1:
            print(f'{i}:\t', end='')
        print(' '.join(map(str, ds)))

def get_ds_allgroups(v, k, lam):
    for name in diffsets:
        vv, kk, ll, G = _parse(name)
        if (vv, kk, ll) == (v, k, lam):
            get_ds_data(v, k, lam, G)
            print()

def init_tab():
    return {field: [] for field in ('v', 'k', 'lambda', 'n', 'status', 'comment')}

def add_tab_entry(T, D):
    v, k, lam, _ = _parse(D)
    for field, value in [('v', v), ('k', k), ('lambda', lam),
                         ('n', k-lam), ('status', get_status(D)),
                         ('comment', get_comment(D))]:
        T[field].append(value)

def show_tab(T):
    return pd.DataFrame(T).style.hide(axis='index')

def is_ds(D):
    """Verify a (v,k,lambda) difference set in a product of cyclic groups.

    D = [v,k,lambda,G,R]. For cyclic G=[v], R contains integers;
    otherwise R contains coordinate vectors in Z/G[0] x ... x Z/G[-1].
    """
    try:
        v, k, lam, G, R = D
        if not isinstance(v, int) or not isinstance(k, int) or not isinstance(lam, int):
            return False
        if not isinstance(G, (list, tuple)) or not G or any(not isinstance(g, int) or g <= 0 for g in G):
            return False
        if math.prod(G) != v or len(R) != k or k < 0 or lam < 0:
            return False
        if k * (k - 1) != lam * (v - 1):
            return False
        if len(G) == 1:
            if any(not isinstance(x, int) or not 0 <= x < G[0] for x in R):
                return False
            elements = [(x,) for x in R]
        else:
            if any(not isinstance(x, (list, tuple)) or len(x) != len(G)
                   or any(not isinstance(y, int) or not 0 <= y < g for y, g in zip(x, G)) for x in R):
                return False
            elements = [tuple(x) for x in R]
        if len(set(elements)) != k:
            return False
        counts = Counter(tuple((a-b) % g for a,b,g in zip(x,y,G))
                         for x in elements for y in elements if x != y)
        return len(counts) == (v-1 if lam else 0) and all(c == lam for c in counts.values())
    except (TypeError, ValueError):
        return False
