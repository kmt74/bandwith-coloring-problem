"""Shared, deterministic data preparation for the revised BTL2 report."""
from pathlib import Path
import collections
import hashlib
import json
import math
import re
import statistics as st
import sys

PAPER = Path(__file__).resolve().parents[1]
DATA = PAPER.parents[1]
sys.path.insert(0, str(DATA / 'src'))
from bcp_bench.weighted_graph import load_graph
from bcp_bench.color_bounds import compute_bounds
from bcp_bench.sat_encodings.pairwise_assignment import encode_pairwise
from bcp_bench.sat_encodings.order_threshold import encode_order_threshold
from bcp_bench.sat_encodings.hybrid_assignment_order import encode_hybrid

RUNS = ['5a3319bb699b','7c9e0a9bfe48','968c372a5ade','c53cff09f2bc','217761d0ad0d']
METHODS = {
 'P-RD':'sat-pairwise-repeated', 'P-ID':'sat-pairwise-incremental',
 'O-RD':'sat-order-repeated', 'O-ID':'sat-order-incremental',
 'CP':'cplex-cp','CM':'cplex-mip','GM':'gurobi-mip','CS':'cp-sat',
 'H-RD':'sat-hybrid-repeated','H-ID':'sat-hybrid-incremental',
 'P-IB':'sat-pairwise-incremental-binary','O-IB':'sat-order-incremental-binary',
 'H-IB':'sat-hybrid-incremental-binary'}
BASE = list(METHODS)[:8]
SAT = [x for x in METHODS if '-' in x]
ENCODERS = {'Pairwise':encode_pairwise,'Order':encode_order_threshold,'Hybrid':encode_hybrid}

def key(g):
    m=re.fullmatch(r'GEOM(\d+)([ab]?)',g)
    return (m[2],int(m[1]))

def load():
    audit=json.loads((DATA/'results/diagnostics/five-experiments-audit.json').read_text(encoding='utf-8'))
    checks={Path(x['path']).name:x['sha256'] for x in audit['experiments']}
    rows=[]
    for i,run in enumerate(RUNS,1):
        p=DATA/'results/raw'/f'coursework-{run}-full.jsonl'
        assert hashlib.sha256(p.read_bytes()).hexdigest()==checks[p.name]
        batch=[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
        assert len(batch)==len({(r['instance_id'],r['method']) for r in batch})==429
        for r in batch: rows.append(dict(r,run=i))
    graphs={r['instance_id']:load_graph(DATA/'data/benchmark'/f"{r['instance_id']}.json") for r in rows}
    ids=sorted(graphs,key=key)
    best={g:min(r['objective'] for r in rows if r['instance_id']==g) for g in ids}
    lower={g:max(math.ceil(r['best_bound']-1e-6) for r in rows if r['instance_id']==g) for g in ids}
    excluded=set()  # Pool all 33 graphs under the stated negligible-environment-effect assumption.
    reverse={v:k for k,v in METHODS.items()}
    for r in rows:
        r['code']=reverse[r['method']]
        r['gref']=100*(r['objective']-best[r['instance_id']])/best[r['instance_id']]
        r['gcert']=100*(r['objective']-math.ceil(r['best_bound']-1e-6))/r['objective']
        r['optimal']=r['status']=='OPTIMAL'
        r['runtime']=True
        r['total']=r['build_time_s']+r['solve_time_s']
        graph=graphs[r['instance_id']]
        assert hashlib.sha256((DATA/'data/benchmark'/f"{r['instance_id']}.json").read_bytes()).hexdigest()==r['instance_sha256']
        c={int(k):v for k,v in r['coloring'].items()}
        assert set(c)==set(range(graph.num_vertices))
        assert all(type(v) is int and v>=1 for v in c.values())
        assert max(c.values())==r['objective']
        assert all(abs(c[u]-c[v])>=w for u,v,w in graph.edges)
        assert 10<=r['best_bound']<=r['objective']
        assert not r['optimal'] or r['objective']==r['best_bound']
    return rows,graphs,ids,best,lower,excluded

ROWS,GRAPHS,IDS,BEST,LOWER,EXCLUDED=load()
RECOVERED={r['instance_id'] for r in ROWS if r.get('recovery_environment_change')}
GROUP={c:[r for r in ROWS if r['code']==c] for c in METHODS}
def rt(code): return [r for r in GROUP[code] if r['runtime']]
def mean(rows,field): return st.mean(r[field] for r in rows)
def median(rows,field): return st.median(r[field] for r in rows)
def optimal(rows): return sum(r['optimal'] for r in rows)
def family(g): return 'GEOM'+key(g)[0]
def band(g): return 0 if GRAPHS[g].num_vertices<=40 else 1 if GRAPHS[g].num_vertices<=80 else 2
def paired(a,b):
    index={(r['run'],r['instance_id']):r for r in GROUP[b]}
    return [(r,index[r['run'],r['instance_id']]) for r in GROUP[a]]
def sign_counts(values):
    return '/'.join(str(sum(x==v for x in values)) for v in [1,0,-1])
def comparison(a,b):
    pairs=paired(a,b)
    common=[(x,y) for x,y in pairs if x['runtime'] and x['optimal'] and y['optimal']]
    def time_sign(x,y):
        u,v=max(x['solve_time_s'],.01),max(y['solve_time_s'],.01)
        return 0 if abs(u-v)<=.1*max(u,v) else 1 if u<v else -1
    signs=[time_sign(x,y) for x,y in common]
    gm=lambda field:math.exp(st.mean(math.log(max(y[field],.01)/max(x[field],.01)) for x,y in common))
    return [a,b,sign_counts([int(x['optimal'])-int(y['optimal']) for x,y in pairs]),sign_counts([(y['objective']>x['objective'])-(y['objective']<x['objective']) for x,y in pairs]),len(common),sign_counts(signs),gm('solve_time_s')]

def sizes():
    result=[]
    for g in IDS:
        graph=GRAPHS[g]
        upper=compute_bounds(graph).upper_bound
        for name,encoder in ENCODERS.items():
            enc=encoder(graph,upper)
            result.append(dict(id=g,encoding=name,n=graph.num_vertices,m=len(graph.edges),U0=upper,variables=enc.num_variables,clauses=enc.num_clauses,order=getattr(enc,'num_order_clauses',0),channel=getattr(enc,'num_channeling_clauses',0),edge=getattr(enc,'num_edge_clauses',0)))
    return result
