"""Send exactly two prepared requests to the explicitly selected free model."""
import pathlib,json,urllib.request,urllib.error,hashlib,datetime,os,sys,time
O=pathlib.Path(__file__).resolve().parent;D=O/'api-protocols'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
if '--execute' not in sys.argv:raise SystemExit('Use --execute after key is configured; no requests made.')
key=os.environ.get('OPENROUTER_API_KEY')
if not key:raise SystemExit('OPENROUTER_API_KEY missing. Do not paste the key in chat.')
pre=json.loads((D/'preflight.json').read_text())
info=json.load(urllib.request.urlopen('https://openrouter.ai/api/v1/models',timeout=30))
model=next(x for x in info['data'] if x['id']==pre['model'])
if not pre['model'].endswith(':free') or any(float(model['pricing'][k])!=0 for k in ('prompt','completion')):raise SystemExit('Refusing non-free model')
if model.get('canonical_slug')!=pre.get('canonical_slug'):raise SystemExit('Model version changed before the calls; review the plan first')
for condition in ['logs_only','logs_plus_memory']:
    folder=D/condition;request_bytes=(folder/'request.json').read_bytes()
    assert hashlib.sha256(request_bytes).hexdigest()==pre['conditions'][condition]['request_sha256']
    if (folder/'attempt.json').exists():raise SystemExit('Refusing duplicate API attempt: '+condition)
    attempt=dict(start_utc=now(),condition=condition,request_sha256=hashlib.sha256(request_bytes).hexdigest(),status='started')
    (folder/'attempt.json').write_text(json.dumps(attempt,indent=2))
    req=urllib.request.Request(pre['endpoint'],data=request_bytes,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=600) as response:
            body=response.read();headers={k:v for k,v in response.headers.items() if k.lower() not in ('set-cookie','authorization')}
        (folder/'response.json').write_bytes(body)
        (folder/'response-headers.json').write_text(json.dumps(headers,indent=2))
        result=json.loads(body)
        if 'error' in result:raise RuntimeError('Provider returned an error; inspect response.json')
        if result.get('model')!=pre['model']:raise RuntimeError('Returned model differs; inspect before comparing')
        choice=result['choices'][0]
        content=choice['message']['content'];(folder/'answer.txt').write_text(content,encoding='utf-8')
        if choice['finish_reason']!='stop':raise RuntimeError('Response incomplete: '+str(choice['finish_reason']))
        parsed=json.loads(content)
        if not isinstance(parsed.get('timeline'),list):raise RuntimeError('Missing timeline; keep raw response, no automatic retry')
        (folder/'answer.json').write_text(json.dumps(parsed,ensure_ascii=False,indent=2),encoding='utf-8')
        attempt.update(status='complete',response_id=result.get('id'),model=result.get('model'),provider=result.get('provider'),usage=result.get('usage'),end_utc=now(),response_sha256=hashlib.sha256(body).hexdigest())
        print(condition,'complete',result.get('id'),flush=True)
    except urllib.error.HTTPError as exc:
        (folder/'http-error.txt').write_bytes(exc.read());attempt.update(status='http_error',http_code=exc.code,end_utc=now())
        raise
    except Exception as exc:
        attempt.update(status='failed',error=type(exc).__name__+': '+str(exc),end_utc=now());raise
    finally:(folder/'attempt.json').write_text(json.dumps(attempt,ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(4)
print('Two API protocols saved. Recall requires a separate evidence-based assessment against the private reference.')
