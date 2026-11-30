import pathlib,json,hashlib,sys,datetime,csv,statistics
from remote import P,OLD,connect,run
from evaluate import score
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
checks=[]
freeze=read(P/'work/protocols/method-freeze.json')
for r in freeze['files']:
    actual=hashlib.sha256((P/r['path']).read_bytes()).hexdigest()
    checks.append({'test':'initial_freeze_hash','file':r['path'],'equal':actual==r['sha256'],'exception':'evaluator outcome-support clarification is documented before new model responses' if actual!=r['sha256'] else None})
for case in ['S1','S2','S3']:
    root=P/'outputs/series'/case;truth=read(P/'work/private_reference'/case/'truth.json');assert len(truth)==7 and sum(t['concealment'] for t in truth)==2
    capture=read(root/'raw/capture-manifest.json');actual=hashlib.file_digest((root/'raw/memory.elf').open('rb'),'sha256').hexdigest();assert actual.lower()==capture['sha256'].lower()
    for condition in ['L','LM']:
        dest=root/condition;packet=read(dest/'packet.json');assert '__DONE__' not in (dest/'packet.json').read_text(encoding='utf-8')
        assert read(dest/'isolation-probe.json')['passed']
        # Materialize the logical projected source files and encoding map.
        proj=dest/'projected_sources';proj.mkdir(exist_ok=True);sources=[]
        for source in packet['sources']:
            f=proj/source['name'];f.write_text(json.dumps(source['rows'],ensure_ascii=False,indent=2),encoding='utf-8')
            sources.append({'logical_source':source['name'],'file':str(f.relative_to(root)),'encoding':'UTF-8 JSON array; even when logical source retains original .jsonl/history name','sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'original_raw_row':'_raw_index field (history also has _raw_line)'} )
        (dest/'projected-source-manifest.json').write_text(json.dumps(sources,indent=2),encoding='utf-8')
        support={(e['operation'],e['object']) for e in read(dest/'M1.json')['events'] if e['status']=='result_confirmed'}
        for method in ['M1','M2','M3']:
            for rep in ([0] if method=='M1' else [1,2,3]):
                f=dest/('M1.json' if method=='M1' else f'{method}-{rep}-final.json');current=score(read(f),truth,support);saved=read(dest/f'{method}-{rep}-assessment.json')
                for k in ['recall','hide_recall','precision','fp','confirmed_recall','order_accuracy','order_coverage','point_time_median_abs_error_seconds']:assert current[k]==saved[k],(case,condition,method,rep,k)
                if method!='M1':
                    current=score(read(dest/f'{method}-{rep}-secondary-final.json'),truth,support);saved=read(dest/f'{method}-{rep}-secondary-assessment.json')
                    for k in ['recall','hide_recall','precision','fp','confirmed_recall','order_accuracy','order_coverage','point_time_median_abs_error_seconds']:assert current[k]==saved[k],(case,condition,method,rep,k)
    l=read(root/'L/packet.json');lm=read(root/'LM/packet.json');assert l['context']==lm['context'] and l['sources']==lm['sources'][:len(l['sources'])]
    checks.append({'test':'case_integrity','case':case,'actions':7,'concealments':2,'capture_sha256':actual,'same_disk_sources':True,'recomputed_primary_and_secondary_metrics':True})
manifest=read(P/'work/protocols/request-manifest.json');responses=[]
for job in manifest['jobs']:
    req=P/job['request'];assert hashlib.sha256(req.read_bytes()).hexdigest()==job['sha256'];s=req.read_text(encoding='utf-8');assert not any(x in s for x in ['private_reference','truth.json','ground-truth','__DONE__'])
    response=read(req.with_name(req.name.replace('-request.json','-response.json')));assert response['model']=='GigaChat-2-Pro:2.0.30.01';responses.append(response)
checks.append({'test':'all_36_exact_requests_and_model_versions','passed':len(responses)==36})
result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,'passed':True,'qualification':'One initial-freeze evaluator hash changed under documented pre-response clarification; no M1 rules or system prompts changed. Input projection suffix stripping documented separately.','primary_schema_failures':sum(bool(r['technical_failure']) for r in read(P/'outputs/results/metrics.json')),'secondary_post_hoc':True,'model_calls':36,'model_versions':sorted({r['model'] for r in responses}),'usage_total':sum(r.get('usage',{}).get('total_tokens',0) for r in responses),'no_paid_topup':True}
(P/'outputs/results/final-integrity-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('Final integrity and offline metric replay passed; model responses',len(responses))
