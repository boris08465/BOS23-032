"""External unblinded deterministic evaluator. Never mounted into analyst jail."""
import pathlib,json,datetime,statistics,itertools,sys
ALIASES={'file_create':'create','file_read':'read','file_stage':'copy','file_copy':'copy','tcp_listen':'listen','tcp_connect':'connect','history_clear':'clear_history','log_redact':'redact_log'}
def stamp(s):
    if not s:return None
    try:return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
    except (TypeError,ValueError):return None
def score(answer,truth,result_support=None):
    events=answer.get('events',[]);targets={(x['operation'],x['object']):i for i,x in enumerate(truth)}
    seen=set();matched={};fp=[];duplicates=[];abstained=[]
    for n,event in enumerate(events):
        if not isinstance(event,dict):fp.append({'index':n,'event':event,'reason':'invalid_schema'});continue
        k=(ALIASES.get(event.get('operation'),event.get('operation')),event.get('object'))
        if k in seen:duplicates.append({'index':n,'event':event});continue
        seen.add(k)
        if event.get('status')=='insufficient_evidence':abstained.append({'index':n,'event':event});continue
        if k in targets:
            i=targets[k];matched[i]={'answer_index':n,'event':event,'truth':truth[i],'basis':'exact operation and exact target object; no partial credit'}
        else:fp.append({'index':n,'event':event,'reason':'unmatched_operation_or_object'})
    tp=len(matched);hide=[i for i,x in enumerate(truth) if x['concealment']];other=[i for i in range(len(truth)) if i not in hide]
    claimed=[i for i,v in matched.items() if v['event'].get('status')=='result_confirmed']
    confirmed=[i for i in claimed if result_support is None or (truth[i]['operation'],truth[i]['object']) in result_support]
    pairs=list(itertools.combinations(sorted(matched),2));correct=sum(matched[i]['answer_index']<matched[j]['answer_index'] for i,j in pairs)
    errors=[];intervals=[]
    for i,v in matched.items():
        e=v['event'];t=truth[i];a,b=stamp(t['guest_start']),stamp(t['guest_end']);p,end=stamp(e.get('time')),stamp(e.get('time_end'))
        if a is None or b is None or p is None:continue
        if end is not None:
            if end<p:intervals.append({'truth_index':i,'invalid':True});continue
            intervals.append({'truth_index':i,'endpoint_mae_seconds':(abs(p-a)+abs(end-b))/2,'overlaps_truth':max(p,a)<=min(end,b),'width_seconds':end-p})
        else:errors.append({'truth_index':i,'absolute_error_seconds':abs(p-(a+b)/2)})
    div=lambda a,b:a/b if b else None
    return {'n':len(truth),'tp':tp,'fp':len(fp),'recall':div(tp,len(truth)),'hide_recall':div(sum(i in matched for i in hide),len(hide)),'other_recall':div(sum(i in matched for i in other),len(other)),'precision':div(tp,tp+len(fp)),'claimed_confirmed_n':len(claimed),'unsupported_confirmation_n':len(claimed)-len(confirmed),'confirmed_n':len(confirmed),'confirmed_recall':div(len(confirmed),len(truth)),'confirmed_hide_recall':div(sum(i in confirmed for i in hide),len(hide)),'order_correct_pairs':correct,'order_covered_pairs':len(pairs),'order_accuracy':div(correct,len(pairs)),'order_coverage':div(len(pairs),len(truth)*(len(truth)-1)//2),'point_time_n':len(errors),'point_time_coverage':div(len(errors),len(truth)),'point_time_median_abs_error_seconds':statistics.median(x['absolute_error_seconds'] for x in errors) if errors else None,'interval_time_n':len(intervals),'interval_endpoint_mae_seconds':statistics.mean(x['endpoint_mae_seconds'] for x in intervals if not x.get('invalid')) if any(not x.get('invalid') for x in intervals) else None,'matched':list(matched.values()),'false_reconstructions':fp,'duplicates':duplicates,'abstained':abstained,'point_time_details':errors,'interval_time_details':intervals}
def main():
    p=pathlib.Path(__file__).resolve().parents[1];rows=[]
    for case in ['S1','S2','S3']:
        truth=json.loads((p/'work/private_reference'/case/'truth.json').read_text())
        for source in ['L','LM']:
            root=p/'outputs/series'/case/source
            support={(e['operation'],e['object']) for e in json.loads((root/'M1.json').read_text())['events'] if e['status']=='result_confirmed'}
            for method in ['M1','M2','M3']:
                for rep in ([0] if method=='M1' else [1,2,3]):
                    f=root/(method+'.json' if method=='M1' else f'{method}-{rep}-final.json')
                    answer=json.loads(f.read_text(encoding='utf-8-sig')) if f.exists() else {'events':[],'technical_failure':'missing_or_failed_generation'}
                    result=score(answer,truth,support);result.update(case=case,source=source,method=method,rep=rep,technical_failure=answer.get('technical_failure'))
                    (root/(f'{method}-{rep}-assessment.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
                    rows.append(result)
        # M0 journal coverage is source characterization, not a fourth predictive model.
        m0=score(json.loads((p/'outputs/series'/case/'L/M1.json').read_text()),truth)
        (p/'outputs/series'/case/'M0-journal-coverage.json').write_text(json.dumps(m0,ensure_ascii=False,indent=2),encoding='utf-8')
    fields=['recall','hide_recall','other_recall','precision','fp','confirmed_recall','order_accuracy','order_coverage','point_time_coverage','point_time_median_abs_error_seconds','interval_time_n']
    compact=[{k:r[k] for k in ['case','source','method','rep','technical_failure']+fields} for r in rows]
    aggregate=[]
    for source in ['L','LM']:
        for method in ['M1','M2','M3']:
            case_means=[]
            for case in ['S1','S2','S3']:
                subset=[r for r in compact if (r['case'],r['source'],r['method'])==(case,source,method)]
                mean=lambda f:statistics.mean(r[f] for r in subset if r[f] is not None) if any(r[f] is not None for r in subset) else None
                case_means.append({'case':case,**{f:mean(f) for f in fields}})
            row={'source':source,'method':method,'independent_cases':3,'case_means':case_means}
            for f in fields:
                v=[r[f] for r in case_means if r[f] is not None];row[f]=statistics.mean(v) if v else None
            aggregate.append(row)
    out=p/'outputs/results';out.mkdir(exist_ok=True);(out/'metrics.json').write_text(json.dumps(compact,ensure_ascii=False,indent=2),encoding='utf-8');(out/'aggregate.json').write_text(json.dumps(aggregate,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps([{k:v for k,v in r.items() if k!='case_means'} for r in aggregate],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
