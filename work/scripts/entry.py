import pathlib,json,sys,runpy
from isolation_probe import probe
result=probe()
mode=sys.argv[1] if len(sys.argv)>1 else 'probe'
if mode=='probe':print(json.dumps(result))
elif mode=='vol':
    sys.argv=['vol.py','--offline','--parallelism','off','--cache-path','/output/cache','-s','/input/symbols','-f','/input/image.elf','-r','json',sys.argv[2]]
    pathlib.Path('/output/cache').mkdir(exist_ok=True)
    from volatility3.cli import main
    main()
else:
    import analyzer
    analyzer.main(mode)
