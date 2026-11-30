"""Verify public file integrity and the saved 36-call series. Standard library only."""
import hashlib,json,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def path(s):
 p=(ROOT/s.replace('\\','/')).resolve()
 if not p.is_relative_to(ROOT):raise ValueError('Path outside bundle')
 return p
manifest=read(ROOT/'MANIFEST.json');bad=[]
for item in manifest['files']:
 f=path(item['path'])
 if not f.is_file() or f.stat().st_size!=item['bytes'] or hashlib.file_digest(f.open('rb'),'sha256').hexdigest()!=item['sha256']:bad.append(item['path'])
if bad:raise SystemExit('Integrity failure: '+', '.join(bad))
jobs=read(ROOT/'work/protocols/request-manifest.json')['jobs'];assert len(jobs)==36
tokens=0
for job in jobs:
 f=path(job['request']);assert hashlib.sha256(f.read_bytes()).hexdigest()==job['sha256']
 tag=f"{job['method']}-{job['rep']}";request=read(f);response=read(f.parent/(tag+'-response.json'));transport=read(f.parent/(tag+'-transport.json'))
 assert transport['request_sha256']==job['sha256']
 assert response['model']=='GigaChat-2-Pro:2.0.30.01'
 assert request['temperature']==.2 and request['repetition_penalty']==1.1 and request['max_tokens']==4096
 assert response['choices'][0]['finish_reason']=='stop'
 tokens+=response.get('usage',{}).get('total_tokens',0)
assert tokens==100509
for case in ['S1','S2','S3']:
 base=ROOT/'outputs/series'/case;L=read(base/'L/packet.json');LM=read(base/'LM/packet.json')
 assert LM['sources'][:len(L['sources'])]==L['sources'],case+' has a different disk component'
 truth=read(ROOT/'work/private_reference'/case/'truth.json');assert len(truth)==7 and sum(bool(t['concealment']) for t in truth)==2
print(f"PASS: {len(manifest['files'])} files; SHA-256; 36 requests and responses; {tokens} tokens; identical disk components; seven actions/two concealments in each case.")
