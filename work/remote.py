import sys,pathlib,shlex,time
P=pathlib.Path(__file__).resolve().parents[1];OLD=P.parent/'41-llm-23-02-bos23-032'
sys.path.insert(0,str(OLD/'work'));from sshops import connect,run
if __name__=='__main__':
    target=sys.argv[1];root='--root' in sys.argv[2:];args=[x for x in sys.argv[2:] if x!='--root'];command=' '.join(args)
    c,j=connect(target)
    try:
        code,out=run(c,command,root=root,timeout=120);print(out,end='');sys.exit(code)
    finally:
        c.close()
        if j:j.close()
