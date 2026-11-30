import pathlib,sys,shutil
sys.path.insert(0,str(pathlib.Path(__file__).parent/'pythonlibs'))
import rpmfile
base=pathlib.Path(__file__).parent
with rpmfile.open(str(base/'kernel-debuginfo.rpm')) as rpm:
    for m in rpm.getmembers():
        if 'vmlinux' in m.name and not m.isdir:
            print(m.name,m.size,flush=True)
            if m.name.endswith('/vmlinux') or m.name.endswith('.debug') or '/vmlinux-' in m.name:
                with rpm.extractfile(m) as source, (base/'vmlinux.debug').open('wb') as dest:
                    shutil.copyfileobj(source,dest,1024*1024)
                print('EXTRACTED',flush=True)
                break
    else: raise RuntimeError('No vmlinux found')
