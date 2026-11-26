import json, math
from common import PAPER as src, ROWS as rows
total=math.fsum(r['wall_time_s'] for r in rows)
summary={'records':len(rows),'wall_time_s':total,'scope':'Sum of wall_time_s over the final retained records; excludes replaced attempts.'}
assert len(rows)==2145
(src/'analysis/runtime_summary.json').write_text(json.dumps(summary,indent=2)+'\n','utf8')
print(json.dumps(summary))
