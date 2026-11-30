import sys,socket,time,json,datetime,os
def log(op,obj):
    with open(path,'a') as f:f.write(json.dumps({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operation':op,'object':obj,'pid':os.getpid()})+'\n')
mode=sys.argv[1]
if mode=='hold':
    obj=sys.argv[2];path=sys.argv[3];f=open(obj,'rb');log('start_worker',obj)
    while True:time.sleep(1)
else:
    host=sys.argv[2];port=int(sys.argv[3]);path=sys.argv[4];obj=host+':'+str(port)
    if mode=='listen':
        s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind((host,port));s.listen(8);log('listen',obj)
        while True:
            c,a=s.accept();log('connect',obj)
            try:
                while True:
                    b=c.recv(65536)
                    if not b:break
                    # Receipt is a network observation, not a labelled file-read action.
                    with open(path,'a') as f:f.write(json.dumps({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'observation':'received','peer':a,'bytes':len(b),'sha256':__import__('hashlib').sha256(b).hexdigest()})+'\n')
            finally:c.close()
    else:
        s=socket.create_connection((host,port));log('connect',obj)
        if mode=='once':s.sendall(b'BOS41 protocol probe\n');s.close()
        else:
            while True:time.sleep(1)
