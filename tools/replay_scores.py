"""Offline replay of the original evaluator. No SSH, network, API or new incident."""
import sys,pathlib,json,math,statistics
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
from evaluate import score
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def same(a,b):
 if a is None or b is None:return a is b
 if isinstance(a,(float,int)) and not isinstance(a,bool):return isinstance(b,(float,int)) and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
 return a==b
numeric=['n','tp','fp','recall','hide_recall','other_recall','precision','claimed_confirmed_n','unsupported_confirmation_n','confirmed_n','confirmed_recall','confirmed_hide_recall','order_correct_pairs','order_covered_pairs','order_accuracy','order_coverage','point_time_n','point_time_coverage','point_time_median_abs_error_seconds','interval_time_n','interval_endpoint_mae_seconds']
rows={'primary':[],'normalized':[]};checked=0
for case in ['S1','S2','S3']:
 truth=read(ROOT/'work/private_reference'/case/'truth.json')
 for source in ['L','LM']:
  base=ROOT/'outputs/series'/case/source;m1=read(base/'M1.json');support={(v['operation'],v['object']) for v in m1['events'] if v['status']=='result_confirmed'}
  for method in ['M1','M2','M3']:
   for rep in ([0] if method=='M1' else [1,2,3]):
    for variant in ['primary','normalized']:
     tag=f'{method}-{rep}'+('-secondary' if variant=='normalized' else '')
     answer=m1 if method=='M1' else read(base/(tag+'-final.json'))
     actual=score(answer,truth,support);expected=read(base/(tag+'-assessment.json'))
     for k in numeric:
      if k in expected and not same(actual.get(k),expected[k]):raise AssertionError((case,source,tag,k,actual.get(k),expected[k]))
     rows[variant].append({'case':case,'source':source,'method':method,'rep':rep,**{k:actual.get(k) for k in numeric}});checked+=1
# Check the aggregate used in the explanatory note against replayed individual values.
saved=read(ROOT/'outputs/results/secondary-aggregate.json')
fields=['recall','hide_recall','other_recall','precision','fp','confirmed_recall','unsupported_confirmation_n','order_accuracy','order_coverage','point_time_coverage','point_time_median_abs_error_seconds','interval_time_n','interval_endpoint_mae_seconds']
for total in saved:
 for k in fields:
  means=[]
  for case in ['S1','S2','S3']:
   vals=[v[k] for v in rows['normalized'] if v['case']==case and v['source']==total['source'] and v['method']==total['method'] and v[k] is not None]
   if vals:means.append(statistics.mean(vals))
  value=statistics.mean(means) if means else None
  assert same(value,total.get(k)),(total['method'],total['source'],k,value,total.get(k))
print(f'PASS: {checked} saved assessments (72 stochastic answers plus M1 for both parsing variants); all selected metrics and six normalized aggregates match. No API or VM access.')
for v in saved:print(v['method'],v['source'],'recall=',round(v['recall']*100,4),'concealment=',round(v['hide_recall']*100,4),'precision=',round(v['precision']*100,4))
