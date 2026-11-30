import pathlib,json,shlex,hashlib,datetime
from sshops import connect,run
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs'
state=json.loads((B/'run-state.json').read_text());R=state['remote'];q=shlex.quote
capture=json.loads((O/'evidence'/'capture-manifest.json').read_text(encoding='utf-8-sig'))
assert pathlib.Path(capture['Image']).exists()
since='2026-11-20 20:00:40 UTC';until=capture['PauseUtc'][:19].replace('T',' ')+' UTC'
manifest=[]
for target in ['server','workstation']:
    c,j=connect(target)
    E=R+'/export-after-capture'
    try:
        code,out=run(c,'test ! -e '+q(E)+' && mkdir -m 700 '+q(E))
        if code:raise RuntimeError(out)
        command='journalctl --utc --no-pager -o json --since '+q(since)+' --until '+q(until)+' > '+q(E+'/system-journal.jsonl')+' && chown user:user '+q(E+'/system-journal.jsonl')+' && chmod 600 '+q(E+'/system-journal.jsonl')
        code,out=run(c,command,True)
        if code:raise RuntimeError(out)
        sf=c.open_sftp()
        files=['system-journal.jsonl']
        if target=='server':
            code,out=run(c,'cp -p '+q(R+'/demo-journal.jsonl')+' '+q(R+'/bash_history')+' '+q(E)+'/')
            if code:raise RuntimeError(out)
            files+=['demo-journal.jsonl','bash_history']
        dest=O/'logs'/target;dest.mkdir(parents=True,exist_ok=True)
        for name in files:
            remote=E+'/'+name;local=dest/name
            code,out=run(c,'sha256sum '+q(remote))
            if code:raise RuntimeError(out)
            remote_hash=out.split()[0]
            sf.get(remote,str(local));digest=hashlib.sha256(local.read_bytes()).hexdigest()
            assert remote_hash==digest
            manifest.append(dict(host=target,remote=remote,local=str(local),bytes=local.stat().st_size,sha256=digest))
        setup=O/'setup-evidence'/target;setup.mkdir(parents=True,exist_ok=True)
        for name,remote in [('baseline.txt',R+'/baseline.txt'),('setup.txt',R+'/setup.txt'),('initial-host.txt','/home/user/bos41-preflight-20261120/host.txt')]:
            sf.get(remote,str(setup/name))
        sf.close()
        print(target,'exported',[(x['bytes'],pathlib.Path(x['local']).name) for x in manifest if x['host']==target],flush=True)
    finally:
        c.close()
        if j:j.close()
(O/'logs'/'export-manifest.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),capture_sha256=capture['SHA256'],since_utc=since,until_utc=until,files=manifest,notes='Journal export uses second-resolution cutoff at capture pause; application log and dedicated disk history copied after capture. No ground truth or terminal buffer is included.'),ensure_ascii=False,indent=2),encoding='utf-8')
print('EXPORT COMPLETE; REMOTE AND LOCAL SHA256 MATCH')
