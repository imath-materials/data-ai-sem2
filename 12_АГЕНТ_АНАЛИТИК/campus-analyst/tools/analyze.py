"""Read-only campus data tool. Python 3.10+, standard library only."""
import argparse, csv, hashlib, json, math, statistics as st
from collections import Counter, defaultdict
from pathlib import Path
BASE = Path(__file__).resolve().parents[1] / 'data'
FILES = {'campus.csv', 'missing_group.csv', 'bad_value.csv', 'single_group.csv'}

def load(name):
    if name not in FILES:
        raise ValueError('Неизвестный учебный файл')
    path = BASE / name
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return rows, reader.fieldnames or [], hashlib.sha256(path.read_bytes()).hexdigest()

def number(s):
    try:
        v = float(s)
        return v if math.isfinite(v) else None
    except (ValueError, TypeError):
        return None

def inspect(name):
    rows, fields, digest = load(name)
    required = {'session_id','people_count','co2_ppm'}
    missing = sorted(required - set(fields))
    invalid = {k:sum(number(r.get(k)) is None for r in rows) for k in ('people_count','co2_ppm') if k in fields}
    ids = [r.get('session_id','') for r in rows]
    duplicate_ids = len(ids) - len(set(ids)) if 'session_id' in fields else 0
    empty_ids = sum(not i for i in ids) if 'session_id' in fields else 0
    groups = dict(Counter(r.get('vent_mode') or '(пусто)' for r in rows)) if 'vent_mode' in fields else {}
    issues = bool(missing or any(invalid.values()) or duplicate_ids or empty_ids or not rows)
    return {'file':name,'sha256':digest,'rows':len(rows),'fields':fields,'missing_required':missing,'invalid_numeric':invalid,'duplicate_ids':duplicate_ids,'empty_ids':empty_ids,'groups':groups,'status':'review_required' if issues else 'ok'}

def stats(name):
    p = inspect(name)
    if p['status']!='ok': return {'file':name,'status':'review_required','reason':'Проверьте качество данных; автоматическое исправление запрещено.','profile':p}
    rows, _, _ = load(name)
    vals = [float(r['co2_ppm']) for r in rows]
    return {'file':name,'sha256':p['sha256'],'status':'ok','n':len(vals),'mean_co2':st.mean(vals),'median_co2':st.median(vals),'min_co2':min(vals),'max_co2':max(vals),'unit':'ppm'}

def correlation(rows):
    x=[float(r['people_count']) for r in rows]; y=[float(r['co2_ppm']) for r in rows]
    if len(x)<3 or len(set(x))<2 or len(set(y))<2: return None
    return st.correlation(x,y)

def relationships(name):
    p=inspect(name)
    if p['status']!='ok': return {'file':name,'status':'review_required','reason':'Сначала разрешите проблемы качества.','profile':p}
    rows,_,_=load(name)
    overall=correlation(rows)
    groups=defaultdict(list)
    for r in rows:
        if r.get('vent_mode'): groups[r['vent_mode']].append(r)
    group_results={g:{'n':len(rs),'r':correlation(rs)} for g,rs in sorted(groups.items())}
    complete=bool(len(groups)>=2 and sum(len(v) for v in groups.values())==len(rows) and overall is not None and all(v['r'] is not None for v in group_results.values()))
    return {'file':name,'sha256':p['sha256'],'status':'ok' if complete else 'insufficient_context','n':len(rows),'overall_r':overall,'groups':group_results,'reason':None if complete else 'Нет достаточных данных для сравнения режимов вентиляции.','causal_claim_allowed':False}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['inspect','stats','relationships']);parser.add_argument('file',choices=sorted(FILES));a=parser.parse_args()
    print(json.dumps({'inspect':inspect,'stats':stats,'relationships':relationships}[a.action](a.file),ensure_ascii=False,indent=2,allow_nan=False))
