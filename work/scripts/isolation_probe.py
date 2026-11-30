import os,json,pathlib,socket,ctypes,datetime
def probe():
    result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'uid':os.getuid(),'gid':os.getgid(),'tests':[]}
    for path in ['/home/user/bos41-revision-tools/outside-control.txt','/input/../outside-control.txt','/proc/1/root/home/user/bos41-revision-tools/outside-control.txt']:
        try:pathlib.Path(path).read_text();ok=False;detail='UNEXPECTED_READ'
        except OSError as e:ok=True;detail=type(e).__name__
        result['tests'].append({'path':path,'denied':ok,'detail':detail})
    try:pathlib.Path('/input/unwanted-write').write_text('probe');readonly=False
    except OSError:readonly=True
    result['input_readonly']=readonly
    try:
        with socket.create_connection(('192.168.41.20',22),timeout=.2):network_denied=False
    except OSError:network_denied=True
    result['network_denied']=network_denied
    libc=ctypes.CDLL(None);result['no_new_privs']=libc.prctl(39,0,0,0,0)==1
    class Header(ctypes.Structure):_fields_=[('version',ctypes.c_uint32),('pid',ctypes.c_int)]
    class Cap(ctypes.Structure):_fields_=[('effective',ctypes.c_uint32),('permitted',ctypes.c_uint32),('inheritable',ctypes.c_uint32)]
    h=Header(0x20080522,0);caps=(Cap*2)();libc.capget(ctypes.byref(h),ctypes.byref(caps));result['effective_capabilities']=[x.effective for x in caps]
    result['passed']=result['uid']==65534 and all(x['denied'] for x in result['tests']) and readonly and network_denied and result['no_new_privs'] and not any(result['effective_capabilities'])
    pathlib.Path('/output/isolation-probe.json').write_text(json.dumps(result,indent=2))
    if not result['passed']:raise RuntimeError('Isolation precondition failed')
    return result
