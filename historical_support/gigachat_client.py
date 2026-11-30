import os,ssl,json,urllib.request,urllib.parse,urllib.error,uuid,pathlib
B=pathlib.Path(__file__).resolve().parent
def tls():
    ctx=ssl.create_default_context()
    cert=B/'gigachat-root.crt'
    if cert.exists():ctx.load_verify_locations(cafile=str(cert))
    return ctx
def request(url,data=None,headers=None,timeout=120):
    payload=None if data is None else (data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode())
    h={'Accept':'application/json',**(headers or {})}
    if payload is not None and 'Content-Type' not in h:h['Content-Type']='application/json'
    req=urllib.request.Request(url,data=payload,headers=h)
    with urllib.request.urlopen(req,context=tls(),timeout=timeout) as r:
        raw=r.read();info={k:v for k,v in r.headers.items() if k.lower() not in ('set-cookie','authorization')}
        return json.loads(raw),raw,info
def token():
    key=os.environ['BOS41_GIGACHAT_AUTHORIZATION_KEY'].strip()
    if key.lower().startswith('basic '):key=key[6:].strip()
    data,_,_=request('https://ngw.devices.sberbank.ru:9443/api/v2/oauth',urllib.parse.urlencode({'scope':'GIGACHAT_API_PERS'}).encode(),{'Authorization':'Basic '+key,'RqUID':str(uuid.uuid4()),'Content-Type':'application/x-www-form-urlencoded'})
    return data['access_token']
def api(access,path,data=None,timeout=120):
    return request('https://api.giga.chat/v1/'+path,data,{'Authorization':'Bearer '+access,'X-Request-ID':str(uuid.uuid4())},timeout)
if __name__=='__main__':
    out=B.parent/'outputs'/'gigachat-protocols';out.mkdir(exist_ok=True)
    access=token();print('AUTHORIZATION OK; access token not saved or displayed',flush=True)
    for path in ['models','balance']:
        try:
            parsed,raw,_=api(access,path)
            (out/(path+'-before.json')).write_bytes(raw)
            print(path,json.dumps(parsed,ensure_ascii=False),flush=True)
        except urllib.error.HTTPError as e:
            (out/(path+'-error.json')).write_bytes(e.read());print(path,'HTTP',e.code,flush=True)
