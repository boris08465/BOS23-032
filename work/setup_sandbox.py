import pathlib,sys,shlex,json,uuid,datetime
from remote import connect,run
P=pathlib.Path(__file__).resolve().parents[1];q=shlex.quote
c,_=connect('server')
try:
    code,out=run(c,'mkdir -p /home/user/bos41-revision-tools/app /home/user/bos41-revision-input/probe /home/user/bos41-revision-output/probe; chmod 755 /home/user/bos41-revision-input/probe; printf "safe-canary-not-a-secret\\n" > /home/user/bos41-revision-tools/outside-control.txt; chmod 644 /home/user/bos41-revision-tools/outside-control.txt; test -s /home/user/bos41-revision-tools/outside-control.txt')
    assert code==0,out
    sf=c.open_sftp()
    for name in ['isolation_probe.py','entry.py']:
        sf.put(str(P/'work/scripts'/name),'/home/user/bos41-revision-tools/app/'+name)
    sf.put(str(P/'work/scripts/sandbox-run.sh'),'/home/user/bos41-revision-tools/sandbox-run.sh');sf.chmod('/home/user/bos41-revision-tools/sandbox-run.sh',0o755)
    sf.close()
    code,out=run(c,'/home/user/bos41-revision-tools/sandbox-run.sh /home/user/bos41-revision-input/probe /home/user/bos41-revision-output/probe probe',root=True,timeout=120)
    print(out);assert code==0
    sf=c.open_sftp();raw=sf.open('/home/user/bos41-revision-output/probe/isolation-probe.json').read();sf.close()
    (P/'work/protocols/isolation-preflight.json').write_bytes(raw)
    print('SANDBOX VERIFIED',raw.decode())
finally:c.close()
