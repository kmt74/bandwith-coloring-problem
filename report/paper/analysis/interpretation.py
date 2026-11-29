"""Reproduce supplementary descriptive statistics used in the discussion."""
from common import *

facts={'methods':{},'incremental':{},'scatter':{},'cases':{}}
for code,rows in GROUP.items():
    timing=rt(code)
    unfinished=[r for r in rows if not r['optimal']]
    facts['methods'][code]={
        'optimal':optimal(rows),'unfinished':len(unfinished),
        'reference_matches':sum(r['objective']==BEST[r['instance_id']] for r in rows),
        'gap_ref_avg':mean(rows,'gref'),'gap_cert_avg':mean(rows,'gcert'),
        'unfinished_gap_ref_avg':mean(unfinished,'gref'),
        'unfinished_gap_cert_avg':mean(unfinished,'gcert'),
        'unfinished_gap_ref_med':median(unfinished,'gref'),
        'unfinished_gap_cert_med':median(unfinished,'gcert'),
        'runtime_optimal':optimal(timing),
        'completed_by_s':{str(t):sum(r['optimal'] and r['solve_time_s']<=t for r in timing) for t in [.01,.1,1,10,30,90.5]},
        'build_avg':mean(timing,'build_time_s'),
        'solve_avg':mean(timing,'solve_time_s'),
        'total_avg':mean(timing,'total')}
for a,b in [('P-ID','P-RD'),('O-ID','O-RD'),('H-ID','H-RD')]:
    common=[(x,y) for x,y in paired(a,b) if x['runtime'] and x['optimal'] and y['optimal']]
    facts['incremental'][a]={
        'pairs_both_optimal':len(common),
        'GM_total':math.exp(st.mean(math.log(max(y['total'],.01)/max(x['total'],.01)) for x,y in common)),
        'build_avg_ratio':mean(rt(b),'build_time_s')/mean(rt(a),'build_time_s'),
        'repeated_build_share':mean(rt(b),'build_time_s')/mean(rt(b),'total'),
        'incremental_build_share':mean(rt(a),'build_time_s')/mean(rt(a),'total')}
for b in ['P-ID','CS']:
    pairs=[(x,y) for x,y in paired('O-ID',b) if x['runtime']]
    facts['scatter'][b]={
        'both_optimal':sum(x['optimal'] and y['optimal'] for x,y in pairs),
        'neither_optimal':sum(not x['optimal'] and not y['optimal'] for x,y in pairs),
        'only_Order_optimal':sum(x['optimal'] and not y['optimal'] for x,y in pairs),
        'only_baseline_optimal':sum(not x['optimal'] and y['optimal'] for x,y in pairs)}
for g in ['GEOM80','GEOM50a','GEOM90b','GEOM110a','GEOM120a','GEOM110b','GEOM120b']:
    facts['cases'][g]={c:[{'run':r['run'],'U':r['objective'],'L':r['best_bound'],'optimal':r['optimal'],'sat_calls':r.get('num_sat_calls'),'build_s':r['build_time_s'],'solve_s':r['solve_time_s']} for r in GROUP[c] if r['instance_id']==g] for c in METHODS}
assert facts['scatter']['P-ID']==dict(both_optimal=73,neither_optimal=32,only_Order_optimal=60,only_baseline_optimal=0)
assert facts['scatter']['CS']==dict(both_optimal=125,neither_optimal=32,only_Order_optimal=8,only_baseline_optimal=0)
assert all(len(rt(c))==165 for c in METHODS)

facts['paired_open']={}
for letter in ['P','O','H']:
    matched=[(a,b) for a,b in paired(letter+'-ID',letter+'-IB') if not a['optimal'] and not b['optimal']]
    facts['paired_open'][letter]={
        'pairs':len(matched),
        'graphs':len({a['instance_id'] for a,b in matched}),
        'reference_ID_better_equal_worse':sign_counts([(a['gref']<b['gref'])-(a['gref']>b['gref']) for a,b in matched]),
        'cert_ID_better_equal_worse':sign_counts([(a['gcert']<b['gcert'])-(a['gcert']>b['gcert']) for a,b in matched]),
        'ID_lower_median':st.median(a['best_bound'] for a,b in matched),
        'IB_lower_median':st.median(b['best_bound'] for a,b in matched)}
assert facts['paired_open']['O']['pairs']==30
assert facts['paired_open']['O']['reference_ID_better_equal_worse']=='25/3/2'
assert facts['paired_open']['O']['cert_ID_better_equal_worse']=='0/0/30'
assert facts['paired_open']['H']['cert_ID_better_equal_worse']=='0/0/33'

facts['comparisons']={}
for a,b in [('O-'+m,'P-'+m) for m in ['RD','ID','IB']]+[(e+'-ID',e+'-RD') for e in ['P','O','H']]+[('H-'+m,'O-'+m) for m in ['RD','ID','IB']]+[('O-ID',c) for c in ['CS','CP','GM','CM']]+[('GM','CM')]:
    cc=comparison(a,b)
    joint=[(x,y) for x,y in paired(a,b) if x['optimal'] and y['optimal']]
    facts['comparisons'][a+'/'+b]={'n':cc[4],'solve_win_tie_loss':cc[5],'gm_solve_B_over_A':cc[6],'gm_total_B_over_A':math.exp(st.mean(math.log(max(y['total'],.01)/max(x['total'],.01)) for x,y in joint))}

(PAPER/'analysis/interpretation.json').write_text(json.dumps(facts,indent=2),encoding='utf-8')
print('Verified supplementary timing, conditional-gap and paired-case statistics.')
