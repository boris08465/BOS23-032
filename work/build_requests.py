import pathlib,json,hashlib,datetime
from remote import P
protocol=json.loads((P/'work/protocols/protocol.json').read_text());jobs=[]
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
for case in ['S1','S2','S3']:
 for condition in ['L','LM']:
    root=P/'outputs/series'/case/condition;packet=read(root/'packet.json');records=read(root/'evidence.json');candidates=read(root/'M1.json')
    for method in ['M2','M3']:
        if method=='M2':data={'context':packet['context'],'records':[{k:r[k] for k in ['id','source','index','host','raw']} for r in records]}
        else:
            relations=[]
            for field in ['pid','object']:
                values={str(r[field]) for r in records if r[field] is not None}
                for value in sorted(values):
                    ids=[r['id'] for r in records if str(r[field])==value]
                    if len(ids)>1:relations.append({'relation':'same_'+field,'value':value,'evidence_ids':ids})
            data={'context':packet['context'],'records':records,'relations':relations,'rule_candidates':candidates['events']}
        for rep in [1,2,3]:
            payload={k:protocol[k] for k in ['model','temperature','repetition_penalty','max_tokens']}
            payload['messages']=[{'role':'system','content':(P/'work/protocols'/(method+'-system.txt')).read_text(encoding='utf-8')},{'role':'user','content':json.dumps(data,ensure_ascii=False,separators=(',',':'))}]
            body=json.dumps(payload,ensure_ascii=False).encode();dest=root/f'{method}-{rep}-request.json'
            if dest.exists():assert dest.read_bytes()==body,'Refusing to replace a request'
            else:dest.write_bytes(body)
            assert all(s not in body.decode() for s in ['ground-truth','private_reference','truth.json','prepared_utc','verified_execution','guest_start','guest_end','host_start','host_end','__DONE__']), 'Forbidden control/reference data'
            jobs.append({'case':case,'source':condition,'method':method,'rep':rep,'request':str(dest.relative_to(P)),'sha256':hashlib.sha256(body).hexdigest(),'utf8_bytes':len(body)})
# Case-blocked interleaving: source and method order alternated by rep. No response affects later bodies.
jobs.sort(key=lambda j:(j['case'],j['rep'],(0 if j['source']=='L' else 1)^(j['rep']%2),(0 if j['method']=='M2' else 1)^(j['rep']%2)))
estimate=sum(j['utf8_bytes']+4096 for j in jobs);assert estimate<protocol['budget_ceiling_tokens']
assert max(j['utf8_bytes']+4096 for j in jobs)<128000
manifest={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'requests':36,'independent_incidents':3,'conditions':2,'stochastic_methods':2,'generations_per_combination':3,'conservative_token_budget_utf8_bytes_plus_output':estimate,'quota_pro_before':39732237,'paid_top_up':False,'contexts':'Fresh two-message API context for every call; no tool access, reference, other scenarios or prior answers. API transport is outside analyst jail.','jobs':jobs}
(P/'work/protocols/request-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('All 36 exact request bodies frozen; conservative token envelope',estimate)
