import sys, pathlib, json, time, argparse, shlex
sys.path.insert(0, str(pathlib.Path(__file__).parent / 'pythonlibs'))
import paramiko

BASE=pathlib.Path(__file__).resolve().parent
def connect(target='server'):
    c=paramiko.SSHClient()
    c.load_host_keys(str(pathlib.Path.home()/'.ssh/known_hosts'))
    c.set_missing_host_key_policy(paramiko.RejectPolicy())
    c.connect('127.0.0.1',22441,username='user',password='<REDACTED_LAB_PASSWORD>',look_for_keys=False,allow_agent=False,timeout=15)
    if target=='server': return c, None
    tunnel=c.get_transport().open_channel('direct-tcpip',('192.168.41.20',22),('192.168.41.10',0))
    w=paramiko.SSHClient()
    # Internal VM key is recorded separately on first contact, never overwrite silently.
    keys=BASE/'vm_known_hosts'
    if keys.exists(): w.load_host_keys(str(keys))
    w.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    w.connect('192.168.41.20',username='user',password='<REDACTED_LAB_PASSWORD>',sock=tunnel,look_for_keys=False,allow_agent=False,timeout=15)
    w.save_host_keys(str(keys))
    return w,c

def run(c,command,root=False,timeout=60):
    if root:
        ch=c.get_transport().open_session();ch.get_pty();ch.exec_command('su - root -c '+shlex.quote(command))
        data=b''; end=time.time()+10
        while time.time()<end:
            if ch.recv_ready():
                data+=ch.recv(65536)
                if b':' in data: break
            time.sleep(.05)
        ch.send('<REDACTED_LAB_PASSWORD>\n'); data=b''
    else:
        ch=c.get_transport().open_session();ch.exec_command(command);data=b''
    end=time.time()+timeout
    while time.time()<end:
        while ch.recv_ready(): data+=ch.recv(65536)
        while ch.recv_stderr_ready(): data+=ch.recv_stderr(65536)
        if ch.exit_status_ready():
            while ch.recv_ready(): data+=ch.recv(65536)
            return ch.recv_exit_status(),data.decode('utf-8','replace')
        time.sleep(.05)
    raise TimeoutError(data.decode('utf-8','replace'))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('target',choices=['server','workstation']);p.add_argument('--root',action='store_true');p.add_argument('--timeout',type=int,default=60);p.add_argument('--file');p.add_argument('command',nargs='?');a=p.parse_args()
    c,jump=connect(a.target)
    try:
        command=pathlib.Path(a.file).read_text(encoding='utf-8') if a.file else a.command
        code,out=run(c,command,a.root,a.timeout);print(out,end='');sys.exit(code)
    finally:
        c.close()
        if jump:jump.close()
