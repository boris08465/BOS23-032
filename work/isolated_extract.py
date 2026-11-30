import pathlib,sys,json,tarfile,time,shlex
from remote import P,OLD,connect,run
case=sys.argv[1];root=P/'outputs/series'/case;raw=root/'raw';raw.mkdir(parents=True,exist_ok=True)
c,_=connect('server');q=shlex.quote
def checked(cmd,root=False):
    code,out=run(c,cmd,root=root,timeout=1200)
    if code:raise RuntimeError(out[-5000:])
    return out
try:
    sf=c.open_sftp();tools='/home/user/bos41-revision-tools'
    if case=='C0':
        archive=P/'work/vol-runtime.tar'
        with tarfile.open(archive,'w') as t:
            for name in ['volatility3','pefile.py']:
                t.add(OLD/'work/pythonlibs'/name,arcname=name,filter=lambda info:None if '__pycache__' in info.name else info)
        sf.put(str(archive),tools+'/vol-runtime.tar');checked('mkdir -p '+tools+'/app/deps; tar xf '+tools+'/vol-runtime.tar -C '+tools+'/app/deps')
    remote='/home/user/bos41-revision-input/'+case+'-memory';output='/home/user/bos41-revision-output/'+case+'-memory'
    checked('mkdir -p '+remote+'/symbols/linux '+output)
    for local,dest in [(raw/'memory.elf',remote+'/image.elf'),(OLD/'work/symbols/linux/alt-server-6.12.74.json',remote+'/symbols/linux/alt-server.json')]:
        try:stat=sf.stat(dest)
        except OSError:stat=None
        if stat is None or stat.st_size!=local.stat().st_size:
            print('Uploading',local.name,local.stat().st_size,flush=True);sf.put(str(local),dest)
    sf.close()
    plugins=['linux.pslist.PsList','linux.bash.Bash'] if case=='C0' else ['linux.pslist.PsList','linux.pstree.PsTree','linux.sockstat.Sockstat','linux.bash.Bash','linux.lsof.Lsof']
    for plugin in plugins:
        dest=raw/(plugin+'.json');remoteout=output+'/'+plugin+'.json'
        if dest.exists() and dest.stat().st_size>5:continue
        command=tools+'/sandbox-run.sh '+remote+' '+output+' vol '+plugin+' > '+remoteout+' 2> '+output+'/'+plugin+'.stderr'
        print('Extracting',case,plugin,flush=True)
        result=checked(command,root=True)
        sf=c.open_sftp()
        for suffix in [plugin+'.json',plugin+'.stderr','isolation-probe.json']:
            sf.get(output+'/'+suffix,str(raw/suffix))
        sf.close()
        data=json.loads(dest.read_text());print('Rows',len(data),flush=True)
    checked('test -s '+remote+'/image.elf')
finally:c.close()
