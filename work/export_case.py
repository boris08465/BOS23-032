import pathlib,json,datetime,shlex,hashlib,sys,subprocess
from remote import P,connect,run
name=sys.argv[1];private=P/'work/private_reference'/name;plan=json.loads((private/'plan.json').read_text());base=plan['base'];root=P/'outputs/series'/name;raw=root/'raw'
assert (raw/'capture-manifest.json').exists(),'Capture before evidence export'
s,_=connect('server');w,j=connect('workstation');q=shlex.quote
def check(c,cmd,root=False):
    rc,out=run(c,cmd,root=root)
    if rc:raise RuntimeError(out)
    return out
try:
    for host,c in [('server',s),('workstation',w)]:
        sf=c.open_sftp()
        for file in ['baseline.txt','setup.txt','case-journal.jsonl','case-history']:
            dest=raw/(host+'-'+file);sf.get(base+'/'+file,str(dest))
            remotehash=check(c,'sha256sum '+q(base+'/'+file)).split()[0]
            assert hashlib.sha256(dest.read_bytes()).hexdigest()==remotehash
        sf.close()
    code='''import os,pathlib,json,datetime,hashlib
b=pathlib.Path(BASE)
skip={'event.py','peer.py','bashrc','baseline.txt','setup.txt','controller-input'}
rows=[]
for p in sorted(b.iterdir()):
 if not p.is_file() or p.name in skip:continue
 s=p.stat();rows.append({'type':'file','path':str(p),'size':s.st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'mtime':datetime.datetime.fromtimestamp(s.st_mtime,datetime.timezone.utc).isoformat(),'ctime':datetime.datetime.fromtimestamp(s.st_ctime,datetime.timezone.utc).isoformat(),'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
rows.append({'type':'complete_directory_inventory','directory':str(b),'excluded_technical_names':sorted(skip),'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'acquisition_relation':'after paused memory capture; read-only observation, no incident commands since capture'})
print(json.dumps(rows))
'''.replace('BASE',repr(base))
    inventory=json.loads(check(s,'python3 -c '+q(code)))
    (raw/'filesystem-observation-journal.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
    vbox='C:/Program Files/Oracle/VirtualBox/VBoxManage.exe'
    for vm in ['alt-server','alt-workstation']:
        r=subprocess.run([vbox,'showvminfo',vm,'--machinereadable'],capture_output=True)
        (raw/(vm+'-parameters.txt')).write_bytes(r.stdout)
    manifest={'case':name,'exported_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':[]}
    for f in raw.iterdir():
        if f.is_file():manifest['files'].append({'file':f.name,'bytes':f.stat().st_size,'sha256':hashlib.file_digest(f.open('rb'),'sha256').hexdigest()})
    (root/'raw-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    # Stop only the dedicated case services after acquisition. No VM reboot.
    for c,units in [(s,['bos41-study-'+name]),(w,['bos41-study-'+name+'-peer','bos41-study-'+name+'-client'])]:
        for unit in units:run(c,'systemctl stop '+q(unit+'.service'),root=True)
    state=json.loads((private/'state.json').read_text());state['phase']='captured_exported_dedicated_services_stopped';(private/'state.json').write_text(json.dumps(state,indent=2))
    print(name,'captured sources exported and hashed; dedicated processes stopped for next independent case')
finally:s.close();w.close();j.close()
