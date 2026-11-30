import socket,sys,time,json,datetime,os
role=sys.argv[1]
def record(event,**fields):
    with open(sys.argv[2],'a',encoding='utf-8') as f:
        f.write(json.dumps(dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),event=event,**fields),separators=(',',':'))+'\n')
if role=='listen':
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(('192.168.41.10',18441));s.listen(1)
        record('listener_start',pid=os.getpid(),bind='192.168.41.10',port=18441)
        c,peer=s.accept()
        with c:
            if peer[0]!='192.168.41.20':raise RuntimeError('Unexpected peer')
            record('connection_accept',pid=os.getpid(),local='192.168.41.10:18441',remote=f'{peer[0]}:{peer[1]}')
            c.sendall(b'BOS41-READY\n')
            while True:
                data=c.recv(4096)
                if not data:raise RuntimeError('Peer disconnected')
                if data==b'BOS41-KEEPALIVE\n':c.sendall(b'OK\n')
else:
    with socket.create_connection(('192.168.41.10',18441),timeout=15) as c:
        c.settimeout(60)
        if c.recv(4096)!=b'BOS41-READY\n':raise RuntimeError('Bad handshake')
        print('CONNECTED',c.getsockname(),c.getpeername(),flush=True)
        while True:
            c.sendall(b'BOS41-KEEPALIVE\n')
            if not c.recv(4096):raise RuntimeError('Listener disconnected')
            time.sleep(15)
