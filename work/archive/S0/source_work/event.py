import sys,json,datetime,os
with open(sys.argv[1],'a',encoding='utf-8') as f:
    f.write(json.dumps(dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),event=sys.argv[2],path=sys.argv[3]),separators=(',',':'))+'\n')
