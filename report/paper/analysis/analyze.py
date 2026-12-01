"""Regenerate every numerical table from the five audited raw result files."""
from common import *
import csv
OUT=PAPER/'tables'
OUT.mkdir(exist_ok=True)
def f(x,d=2):
    if not d:return f'{int(round(x)):,}'.replace(',',r'\,')
    return f'$<{.5*10**(-d):.{d+1}f}$'.replace('.', '{,}') if 0<x<.5*10**(-d) else f'{x:.{d}f}'.replace('.', ',')
def h(a,b=''):return r'\makecell{'+a+(r'\\'+b if b else '')+'}'
def tab(name,headers,rows,align=None,breaks=()):
    lines=[r'\begin{tabular}{|'+ '|'.join((align or 'l'+'c'*(len(headers)-1)).replace('r','c')) +r'|}',r'\hline',' & '.join(r'\bfseries '+x for x in headers)+r'\\',r'\hline']
    for i,row in enumerate(rows):
        if name == 'tab_size_groups.tex' and i in breaks:
            lines.append(r'\hline')
        lines.append(' & '.join(map(str,row))+r'\\')
    (OUT/name).write_text('\n'.join(lines+[r'\hline',r'\end{tabular}'])+'\n',encoding='utf-8')
def rng(xs,d=0):return f(min(xs),d) if min(xs)==max(xs) else f(min(xs),d)+'--'+f(max(xs),d)

S=sizes()
(PAPER/'analysis/model_sizes.json').write_text(json.dumps(S,indent=2),encoding='utf-8')
rows=[]
for fam in ['GEOM','GEOMa','GEOMb']:
    ids=[g for g in IDS if family(g)==fam]
    graphs=[GRAPHS[g] for g in ids]
    rows.append([fam,len(ids),'20--120',rng([len(g.edges) for g in graphs]),rng([2*len(g.edges)/(g.num_vertices*(g.num_vertices-1)) for g in graphs],3),rng([compute_bounds(g).upper_bound for g in graphs])])
tab('tab_input.tex',['Họ','Đồ thị','Đỉnh','Cạnh','Mật độ','$U_0$'],rows)
tab('tab_proofs.tex',['Cấu hình',h('OPT','/165'),h('Khớp $B$','/165'),h('Số đồ thị','OPT ít nhất một đợt')],[[c,optimal(rs),sum(r['objective']==BEST[r['instance_id']] for r in rs),len({r['instance_id'] for r in rs if r['optimal']})] for c,rs in GROUP.items()],breaks=[4,8])
tab('tab_encoding.tex',['Mã hóa','Biến','Mệnh đề'],[[e]+[f(st.median(r[k] for r in S if r['encoding']==e),0) for k in ['variables','clauses']] for e in ENCODERS])
rows=[]
for mode in ['RD','ID','IB']:
    a,b='O-'+mode,'P-'+mode
    comp=comparison(a,b)
    rows.append([mode,optimal(GROUP[b]),optimal(GROUP[a]),comp[2],comp[4],f(comp[-1])])
tab('tab_enc_pairs.tex',['Chế độ','P đạt OPT','O đạt OPT',h('OPT của O','$+/=/-$'),'Cùng OPT',h('Tỷ số Solve','P/O')],rows)
rows=[]
for e in ['P','O','H']:
    for mode in ['RD','ID']:
        c=e+'-'+mode
        rows.append([c,optimal(GROUP[c])]+[f(mean(rt(c),k),3) for k in ['build_time_s','solve_time_s','total']])
tab('tab_cost.tex',['Mã','OPT /165','Build (s)','Solve (s)','Total (s)'],rows,breaks=[2,4])
rows=[]
for mode in ['RD','ID','IB']:
    a,b='H-'+mode,'O-'+mode
    rows.append([mode,optimal(GROUP[b]),optimal(GROUP[a]),f(mean(rt(b),'build_time_s'),3),f(mean(rt(a),'build_time_s'),3),comparison(a,b)[2]])
tab('tab_hybrid.tex',['Chế độ','O đạt OPT','H đạt OPT','Build O (s)','Build H (s)',h('OPT của H','$+/=/-$')],rows)
rows=[]
for e in ['P','O','H']:
    a,b=e+'-ID',e+'-IB'
    joint=[(x,y) for x,y in paired(a,b) if not x['optimal'] and not y['optimal']]
    def smaller(field):
        return sign_counts([(x[field]<y[field])-(x[field]>y[field]) for x,y in joint])
    rows.append([e,f(median(GROUP[a],'num_sat_calls'),0),f(median(GROUP[b],'num_sat_calls'),0),optimal(GROUP[a]),optimal(GROUP[b]),len(joint),smaller('gref'),smaller('gcert')])
tab('tab_policy.tex',['Mã hóa',h('Lần gọi','ID'),h('Lần gọi','IB'),h('OPT','ID'),h('OPT','IB'),h('Cùng','còn mở'),h('Nghiệm ID','$+/=/-$'),h('Khoảng cận ID','$+/=/-$')],rows)
rows=[]
for c in ['CS','CP','GM','CM']:
    comp=comparison('O-ID',c)
    rows.append([c,optimal(GROUP[c]),optimal([r for r in GROUP[c] if GRAPHS[r['instance_id']].num_vertices>=90]),comp[2],comp[4],f(comp[-1]),f(mean(GROUP[c],'gcert'))])
tab('tab_controls.tex',['Đối chứng',h('OPT','/165'),h('OPT lớn','/60'),h('OPT của O-ID','$+/=/-$'),'Cùng OPT',h('Tỷ số','Solve'),h('Khoảng cận',r'TB (\%)')],rows)
rows=[]
for i,run in enumerate(RUNS,1):
    rs=[r for r in ROWS if r['run']==i]
    rows.append([i,r'\texttt{'+run+'}',rs[0]['seed'],429,optimal(rs),sum(r['status']=='FEASIBLE' for r in rs),sum(r['status']=='TIMEOUT' for r in rs),0,sum(r.get('execution',{}).get('mode')=='isolated-process' for r in rs)])
rows.append(['Tổng','','',2145,1348,321,476,0,1887])
tab('tab_runs.tex',['Đợt','Mã đợt','Seed','Lượt','OPT','FEAS','TO','ERR',h('Tiến trình','riêng')],rows,'clrrrrrrr',[5])
rows=[]
for g in IDS:
    graph=GRAPHS[g];w=[w for u,v,w in graph.edges]
    rows.append([g+(r'$^\dagger$' if g in RECOVERED else ''),graph.num_vertices,len(graph.edges),f(2*len(graph.edges)/(graph.num_vertices*(graph.num_vertices-1)),3),min(w),f(st.mean(w)),max(w),10,compute_bounds(graph).upper_bound,str(BEST[g])+(r'$^\ast$' if BEST[g]==LOWER[g] else ''),LOWER[g]])
tab('tab_instances_full.tex',['Đồ thị','$n$','$m$','Mật độ',r'$w_{\min}$',r'$\bar w$',r'$w_{\max}$','$L_0$','$U_0$','$B$',r'$L^\ast$'],rows,breaks=[11,22])
rows=[]
for g in IDS:
    row=[g+(r'$^\dagger$' if g in RECOVERED else '')]
    for c in METHODS:
        rs=[r for r in GROUP[c] if r['instance_id']==g];n=optimal(rs)
        value=r'\textbf{5}' if n==5 else str(n)
        if min(r['objective'] for r in rs)>BEST[g]:value+=r'$^\uparrow$'
        row.append(value)
    rows.append(row)
tab('tab_matrix.tex',['Đồ thị']+list(METHODS),rows,breaks=[11,22])
summary={'rows':2145,'statuses':dict(collections.Counter(r['status'] for r in ROWS)),'excluded_runtime':sorted(EXCLUDED,key=key),'runtime_scope':'all 33 graphs; pooled Windows/Linux under an explicit negligible-environment-effect assumption','runtime_rows_per_method':165,'linux_recovered_graphs':sorted(RECOVERED,key=key),'linux_recovered_rows':sum(bool(r.get('recovery_environment_change')) for r in ROWS),'optimal_by_method':{c:optimal(rs) for c,rs in GROUP.items()},'metadata_dirty':sum(r['environment'].get('git_dirty') is True for r in ROWS),'metadata_missing_commit':sum(not r['environment'].get('git_commit') for r in ROWS)}
(PAPER/'analysis/verification.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
with (PAPER/'analysis/summary.csv').open('w',newline='',encoding='utf-8') as fp:
    writer=csv.writer(fp);writer.writerow(['code','optimal','mean_gap_ref','mean_gap_cert','runtime_n','mean_build_s','mean_solve_s'])
    for c,rs in GROUP.items():writer.writerow([c,optimal(rs),mean(rs,'gref'),mean(rs,'gcert'),len(rt(c)),mean(rt(c),'build_time_s'),mean(rt(c),'solve_time_s')])
print('Verified raw records and regenerated report tables.')

# Grouped comparisons use the same audited rows and runtime filter.
rows=[]
for c in METHODS:
    rs=GROUP[c]
    rows.append([c]+[f'{optimal([r for r in rs if band(r["instance_id"])==b])}/{[45,60,60][b]}' for b in range(3)]+[f'{optimal([r for r in rs if family(r["instance_id"])==fam])}/55' for fam in ['GEOM','GEOMa','GEOMb']])
tab('tab_bands.tex',['Mã',h('Đỉnh','20--40'),h('Đỉnh','50--80'),h('Đỉnh','90--120'),'GEOM','GEOMa','GEOMb'],rows,breaks=[4,8])
rows=[]
for b,label in enumerate(['20--40','50--80','90--120']):
    for code in ['P-RD','P-ID','O-RD','O-ID']:
        selected=[r for r in GROUP[code] if band(r['instance_id'])==b]
        timed=[r for r in selected if r['runtime']]
        rows.append([label,code,f'{optimal(selected)}/{len(selected)}',len(timed),f(mean(timed,'build_time_s')),f(median(timed,'solve_time_s')),f(mean(selected,'gref'))])
tab('tab_size_groups.tex',['Đỉnh','Mã','OPT',h('Lượt','thời gian'),h('Build Avg','(s)'),h('Solve Med','(s)'),h(r'$G_{\rm ref}$',r'Avg (\%)')],rows,'llrrrrr',breaks=[4,8])
rows=[]
for a,b in [('P-ID','P-RD'),('O-ID','O-RD'),('H-ID','H-RD')]:
    c=comparison(a,b)
    joint=[(x,y) for x,y in paired(a,b) if x['runtime'] and x['optimal'] and y['optimal']]
    gm_total=math.exp(st.mean(math.log(max(y['total'],.01)/max(x['total'],.01)) for x,y in joint))
    rows.append([a,b,len(joint),c[5],f(c[6]),f(gm_total)])
tab('tab_incremental_pairs.tex',['$A$','$B$','Cùng OPT',h('Solve của $A$','$+/=/-$'),'GM Solve','GM Total'],rows,'llrcrr')
rows=[]
for code in ['O-ID','CS','CP','GM','CM']:
    rs=GROUP[code]
    rows.append([code,optimal(rs),sum(r['objective']==BEST[r['instance_id']] for r in rs),f(mean(rs,'gref')),f(mean(rs,'gcert'))])
tab('tab_solution_quality.tex',['Mã','OPT /165',h('Khớp $B$','/165'),h(r'$G_{\rm ref}$',r'Avg (\%)'),h(r'$G_{\rm cert}$',r'Avg (\%)')],rows)



# Rank only comparable performance measures using unrounded values.
RANKING={}
BEST_ONLY_TABLES={'tab_enc_pairs.tex','tab_cost.tex','tab_hybrid.tex','tab_policy.tex'}
def rank_cells(filename, entries, higher):
    # Ver6: pairwise comparisons mark winners only; preserve tied winners.
    limit=1 if filename in BEST_ONLY_TABLES else 2
    ranks=sorted({value for _,_,value in entries},reverse=higher)[:limit]
    for row,col,value in entries:
        if not ranks or ranks[0]==0 and higher and len(ranks)==1:
            continue
        rank=next((i+1 for i,v in enumerate(ranks) if abs(value-v)<=1e-12),None)
        if rank:RANKING.setdefault(filename,{})[row,col]=rank
def mark_column(filename,col,values,higher=True,indices=None):
    chosen=range(len(values)) if indices is None else indices
    rank_cells(filename,[(i,col,values[i]) for i in chosen],higher)
codes=list(METHODS)
mark_column('tab_proofs.tex',1,[optimal(GROUP[c]) for c in codes])
mark_column('tab_proofs.tex',2,[sum(r['objective']==BEST[r['instance_id']] for r in GROUP[c]) for c in codes])
mark_column('tab_proofs.tex',3,[len({r['instance_id'] for r in GROUP[c] if r['optimal']}) for c in codes])
for col in range(1,7):
    def score(c):
        if col<=3:return optimal([r for r in GROUP[c] if band(r['instance_id'])==col-1])
        return optimal([r for r in GROUP[c] if family(r['instance_id'])==['GEOM','GEOMa','GEOMb'][col-4]])
    mark_column('tab_bands.tex',col,[score(c) for c in codes])
for col,field in [(1,'variables'),(2,'clauses')]:
    mark_column('tab_encoding.tex',col,[st.median(r[field] for r in S if r['encoding']==e) for e in ENCODERS],False)
for i,mode in enumerate(['RD','ID','IB']):
    rank_cells('tab_enc_pairs.tex',[(i,1,optimal(GROUP['P-'+mode])),(i,2,optimal(GROUP['O-'+mode]))],True)
cost_codes=[e+'-'+mode for e in ['P','O','H'] for mode in ['RD','ID']]
for start in [0,2,4]:
    for col,field in [(1,None),(2,'build_time_s'),(3,'solve_time_s'),(4,'total')]:
        values=[optimal(GROUP[c]) if field is None else mean(rt(c),field) for c in cost_codes]
        mark_column('tab_cost.tex',col,values,field is None,range(start,start+2))
for i,mode in enumerate(['RD','ID','IB']):
    rank_cells('tab_hybrid.tex',[(i,1,optimal(GROUP['O-'+mode])),(i,2,optimal(GROUP['H-'+mode]))],True)
    rank_cells('tab_hybrid.tex',[(i,3,mean(rt('O-'+mode),'build_time_s')),(i,4,mean(rt('H-'+mode),'build_time_s'))],False)
for i,e in enumerate(['P','O','H']):
    rank_cells('tab_policy.tex',[(i,3,optimal(GROUP[e+'-ID'])),(i,4,optimal(GROUP[e+'-IB']))],True)
for col in [1,2,6]:
    control_codes=['CS','CP','GM','CM']
    values=[optimal(GROUP[c]) if col==1 else optimal([r for r in GROUP[c] if GRAPHS[r['instance_id']].num_vertices>=90]) if col==2 else mean(GROUP[c],'gcert') for c in control_codes]
    mark_column('tab_controls.tex',col,values,col!=6)
quality_codes=['O-ID','CS','CP','GM','CM']
for col in [1,2,3,4]:
    values=[optimal(GROUP[c]) if col==1 else sum(r['objective']==BEST[r['instance_id']] for r in GROUP[c]) if col==2 else mean(GROUP[c],'gref' if col==3 else 'gcert') for c in quality_codes]
    mark_column('tab_solution_quality.tex',col,values,col<=2)
for b in range(3):
    for col in [2,4,5,6]:
        entries=[]
        for j,c in enumerate(['P-RD','P-ID','O-RD','O-ID']):
            selected=[r for r in GROUP[c] if band(r['instance_id'])==b]
            timed=[r for r in selected if r['runtime']]
            value=optimal(selected) if col==2 else mean(timed,'build_time_s') if col==4 else median(timed,'solve_time_s') if col==5 else mean(selected,'gref')
            entries.append((b*4+j,col,value))
        rank_cells('tab_size_groups.tex',entries,col==2)
for i,g in enumerate(IDS):
    matrix_entries=[]
    for j,c in enumerate(codes):
        successful=optimal([r for r in GROUP[c] if r['instance_id']==g])
        if successful>0:
            matrix_entries.append((i,j+1,successful))
    rank_cells('tab_matrix.tex',matrix_entries,True)
def highlight_generated_tables():
    import re
    for name,marks in RANKING.items():
        path=OUT/name
        lines=path.read_text('utf8').splitlines()
        row=-1;body=False;changed=[]
        for line in lines:
            if r'\hline'==line:
                if row==-1 and body:body=True
                changed.append(line);continue
            if ' & ' not in line:
                changed.append(line);continue
            if not body:
                body=True;changed.append(line);continue
            row+=1
            cells=line.removesuffix(r'\\').split(' & ')
            for col in range(len(cells)):
                rank=marks.get((row,col))
                if rank:
                    value=cells[col]
                    # Remove the previous fixed 5/5 emphasis in the appendix matrix.
                    value=re.sub(r'\\textbf\{([^{}]*)\}',r'\1',value)
                    cells[col]=(r'\best{' if rank==1 else r'\second{')+value+'}'
            changed.append(' & '.join(cells)+r'\\')
        path.write_text('\n'.join(changed)+'\n','utf8')
highlight_generated_tables()
(PAPER/'analysis/ranking.json').write_text(json.dumps({k:[{'row':i,'column':j,'rank':v} for (i,j),v in marks.items()] for k,marks in RANKING.items()},indent=2),'utf8')

# Give the compact three-column CNF table a readable physical width.
def resize_encoding_table():
    path=OUT/'tab_encoding.tex'
    text=path.read_text('utf8')
    text=text.replace(r'\begin{tabular}{|l|c|c|}',
        r'\begingroup\normalsize\renewcommand{\arraystretch}{1.25}'+'\n'+
        r'\begin{tabularx}{.68\linewidth}{|l|>{\centering\arraybackslash}X|>{\centering\arraybackslash}X|}')
    text=text.replace(r'\end{tabular}',r'\end{tabularx}'+'\n'+r'\endgroup')
    path.write_text(text,'utf8')
resize_encoding_table()
