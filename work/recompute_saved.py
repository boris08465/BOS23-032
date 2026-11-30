"""Offline replay; no model calls, SSH or incident execution."""
import pathlib,json,sys
from evaluate import score
P=pathlib.Path(__file__).resolve().parents[1];out=[]
for case in ['S1','S2','S3']:
 truth=json.loads((P/'work/private_reference'/case/'truth.json').read_text(encoding='utf-8'))
 for condition in ['L','LM']:
    root=P/'outputs/series'/case/condition;m1=json.loads((root/'M1.json').read_text(encoding='utf-8'));support={(r['operation'],r['object']) for r in m1['events'] if r['status']=='result_confirmed'}
    for f in sorted(root.glob('*-final.json')):
        answer=json.loads(f.read_text(encoding='utf-8'));scored=score(answer,truth,support);out.append({'case':case,'source':condition,'answer':f.name,**{k:scored[k] for k in ['tp','fp','recall','hide_recall','precision','confirmed_recall','order_accuracy','order_coverage','point_time_n','point_time_median_abs_error_seconds']}})
(P/'outputs/results/offline-recomputed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
print('Offline replay complete:',len(out),'saved stochastic answers, primary and exploratory separately')
