import pathlib,subprocess,os,json,sys,hashlib,base64,datetime
from sshops import connect,run
sys.path.insert(0,str(pathlib.Path(__file__).parent/'pythonlibs'))
from elftools.elf.elffile import ELFFile
B=pathlib.Path(__file__).parent.resolve();O=B.parent/'outputs';D=B/'symbols'/'linux';D.mkdir(parents=True,exist_ok=True)
s,_=connect('server')
try:
    code,out=run(s,'cat /boot/System.map-$(uname -r)',True)
    if code:raise RuntimeError(out)
    (B/'System.map').write_text(out.replace('\r','').lstrip('\n'),encoding='ascii',newline='\n')
    code,banner=run(s,'cat /proc/version')
    if code:raise RuntimeError(banner)
finally:s.close()
with (B/'vmlinux.debug').open('rb') as f:
    elf=ELFFile(f)
    assert elf.has_dwarf_info()
    symtab=elf.get_section_by_name('.symtab'); sym=symtab.get_symbol_by_name('linux_banner')[0]
    sec=elf.get_section(sym['st_shndx']);off=sym['st_value']-sec['sh_addr']
    kernel_banner=sec.data()[off:off+sym['st_size']].rstrip(b'\x00').decode()
assert kernel_banner==banner,repr((kernel_banner,banner))
outpath=D/'alt-server-6.12.74.json'
env=dict(os.environ,GOMEMLIMIT='3GiB')
with outpath.open('wb') as f:
    p=subprocess.run([str(B/'dwarf2json.exe'),'linux','--elf',str(B/'vmlinux.debug'),'--system-map',str(B/'System.map')],stdout=f,stderr=subprocess.PIPE,env=env)
if p.returncode:raise RuntimeError(p.stderr.decode())
data=json.loads(outpath.read_text(encoding='utf-8'))
for name in ['task_struct','mm_struct','sock','inet_sock','tcp_sock','file','socket','hlist_head']:
    assert name in data['user_types'],name
for name in ['linux_banner','init_task','init_net','socket_file_ops','sockfs_dentry_operations']:
    assert name in data['symbols'],name
encoded=data['symbols']['linux_banner'].get('constant_data')
if encoded:assert base64.b64decode(encoded).rstrip(b'\x00').decode()==banner
meta=dict(status='ready-before-incident',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),kernel_banner=banner,isf=str(outpath),isf_sha256=hashlib.sha256(outpath.read_bytes()).hexdigest(),dwarf2json_version='0.9.0',volatility3_version='2.28.2',types=len(data['user_types']),symbols=len(data['symbols']),package_source='https://git.altlinux.org/tasks/408721/build/100/x86_64/rpms/kernel-image-6.12-debuginfo-6.12.74-alt1.x86_64.rpm',limitation='No memory image captured; actual plugin execution against this incident remains untested until capture is authorized.')
(B/'symbols-ready.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
(O/'analysis-tools-readiness.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(meta,ensure_ascii=False,indent=2),flush=True)
