import sys,json,datetime,os
with open(sys.argv[1],'a') as f:f.write(json.dumps({'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operation':sys.argv[2],'object':sys.argv[3],'pid':os.getppid(),'result':'utility_exit_zero'})+'\n')
