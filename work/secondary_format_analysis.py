"""EXPLORATORY post hoc lossless JSON-array wrapping. Never replaces primary results."""
import json,pathlib,sys,statistics,datetime,subprocess,csv
from remote import P
from evaluate import score
rootout=P/'outputs/results';assert len(list((P/'outputs/series').glob('S*/L*/M[23]-*-response.json')))==36
assert (P/'work/protocols/api-balance-after.json').exists(),'Wait until primary generation series has finished'
rows=[];normalizations=[]
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
for case in ['S1','S2','S3']:
 truth=read(P/'work/private_reference'/case/'truth.json')
 for condition in ['L','LM']:
    root=P/'outputs/series'/case/condition;support={(e['operation'],e['object']) for e in read(root/'M1.json')['events'] if e['status']=='result_confirmed'}
    for method in ['M1','M2','M3']:
     for rep in ([0] if method=='M1' else [1,2,3]):
        if method=='M1':answer=read(root/'M1.json')
        else:
            tag=f'{method}-{rep}-secondary';response=read(root/f'{method}-{rep}-response.json')
            try:
                choice=response['choices'][0];assert choice['finish_reason']=='stop'
                s=choice['message']['content'].strip()
                if s.startswith('```'):s='\n'.join(s.splitlines()[1:]).rsplit('```',1)[0]
                data=json.loads(s);wrapped=isinstance(data,list)
                if wrapped:data={'events':data}
                assert isinstance(data,dict) and isinstance(data.get('events'),list)
                assert all(isinstance(e,dict) and isinstance(e.get('operation'),str) and isinstance(e.get('object'),str) and isinstance(e.get('evidence_ids'),list) for e in data['events'])
                normalizations.append({'case':case,'source':condition,'method':method,'rep':rep,'top_level_array_wrapped':wrapped,'event_fields_changed':False})
                (root/(tag+'-parsed.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
                result=subprocess.run([sys.executable,'-X','utf8',str(P/'work/run_isolated.py'),case,condition,'verify',tag],capture_output=True,text=True,encoding='utf-8');assert result.returncode==0,result.stdout+result.stderr
                checked=read(root/(tag+'-verified.json'))
                if method=='M3':answer=checked
                else:answer={**data,'diagnostic_provenance_audit':checked['verification'],'diagnostic_only':'M2 claims remain unfiltered; the identical verifier is used only for an external citation audit'}
            except (AssertionError,ValueError,KeyError,IndexError) as e:answer={'events':[],'technical_failure':str(e)}
            (root/(tag+'-final.json')).write_text(json.dumps(answer,ensure_ascii=False,indent=2),encoding='utf-8')
        assessment=score(answer,truth,support);assessment.update(case=case,source=condition,method=method,rep=rep,technical_failure=answer.get('technical_failure'),analysis='exploratory_post_hoc_lossless_array_wrapping')
        rejected_indices={r['index'] for r in answer.get('diagnostic_provenance_audit',{}).get('rejected',[])}
        for match in assessment['matched']:
            match['citation_assessment']='rejected by truth-free semantic rules' if match['answer_index'] in rejected_indices else 'accepted by truth-free semantic rules'
            match['result_support_under_common_rules']=(match['truth']['operation'],match['truth']['object']) in support
        (root/f'{method}-{rep}-secondary-assessment.json').write_text(json.dumps(assessment,ensure_ascii=False,indent=2),encoding='utf-8');rows.append(assessment)
fields=['recall','hide_recall','other_recall','precision','fp','confirmed_recall','unsupported_confirmation_n','order_accuracy','order_coverage','point_time_coverage','point_time_median_abs_error_seconds','interval_time_n','interval_endpoint_mae_seconds']
compact=[{k:r[k] for k in ['case','source','method','rep','technical_failure']+fields} for r in rows];aggregate=[];variability=[]
for condition in ['L','LM']:
 for method in ['M1','M2','M3']:
    means=[]
    for case in ['S1','S2','S3']:
        part=[r for r in compact if (r['case'],r['source'],r['method'])==(case,condition,method)]
        m={'case':case}
        for f in fields:
            values=[r[f] for r in part if r[f] is not None];m[f]=statistics.mean(values) if values else None
            variability.append({'case':case,'source':condition,'method':method,'metric':f,'valid_generations':len(values),'mean':m[f],'min':min(values) if values else None,'max':max(values) if values else None,'stdev':statistics.stdev(values) if len(values)>1 else None})
        means.append(m)
    row={'source':condition,'method':method,'independent_cases':3,'case_means':means,'valid_case_counts':{}}
    for f in fields:
        values=[m[f] for m in means if m[f] is not None];row[f]=statistics.mean(values) if values else None;row['valid_case_counts'][f]=len(values)
    aggregate.append(row)
for filename,data in [('secondary-metrics.json',compact),('secondary-aggregate.json',aggregate),('secondary-repetition-spread.json',variability)]:
    (rootout/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
with (rootout/'secondary-metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(compact[0]));w.writeheader();w.writerows(compact)
note={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXPLORATORY; NOT pre-registered primary evaluation','reason':'Primary responses were valid top-level JSON arrays, violating the requested events-object schema. After completion of all primary generations, only lossless array -> {events: array} wrapping is allowed here; no changed event fields, prompts, retries or event-match criteria. Strict primary outcomes remain unchanged.','normalizations':normalizations,'new_model_calls':0,'scoring':'same frozen operation/object matching and same independent-state support rules as primary evaluator; unblinded'}
(rootout/'secondary-analysis-protocol.json').write_text(json.dumps(note,indent=2),encoding='utf-8')
print(json.dumps([{k:v for k,v in a.items() if k not in ['case_means','valid_case_counts']} for a in aggregate],ensure_ascii=False,indent=2))
