import sys,json,pathlib,shlex,datetime
from remote import P,connect,run
case,condition=sys.argv[1:3];mode=sys.argv[3] if len(sys.argv)>3 else 'prepare';root=P/'outputs/series'/case/condition
tag=case+'-'+condition+('-'+sys.argv[4] if mode=='verify' else '')
c,_=connect('server');q=shlex.quote
try:
    input='/home/user/bos41-revision-input/'+tag;output='/home/user/bos41-revision-output/'+tag
    rc,out=run(c,'mkdir -p '+input+' '+output);assert rc==0
    sf=c.open_sftp();sf.put(str(P/'work/scripts/analyzer.py'),'/home/user/bos41-revision-tools/app/analyzer.py');sf.put(str(root/'packet.json'),input+'/packet.json')
    if mode=='verify':sf.put(str(root/(sys.argv[4]+'-parsed.json')),input+'/answer.json')
    sf.close();cmd='/home/user/bos41-revision-tools/sandbox-run.sh '+input+' '+output+' '+mode
    rc,out=run(c,cmd,root=True,timeout=120)
    audit={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':cmd,'returncode':rc,'stdout':out,'input_packet':'packet.json','mode':mode,'transport':'Paramiko outside jail; no truth/control sources mounted'}
    (root/(tag+'-execution.json')).write_text(json.dumps(audit,indent=2),encoding='utf-8');assert rc==0,out
    sf=c.open_sftp()
    for filename in ['isolation-probe.json','evidence.json',('M1.json' if mode=='prepare' else 'verified.json')]:
        dest=root/filename if mode=='prepare' else root/(sys.argv[4]+'-'+filename)
        sf.get(output+'/'+filename,str(dest))
    sf.close()
finally:c.close()
