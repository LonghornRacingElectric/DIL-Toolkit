"""Repeat the matched single-car desktop tests. Each session restores the profile."""
import sys, subprocess, os
from benchmark import TMP, HERE, PAD, RUN_ORDER, VARIANTS, read, files, ORIGINAL, app_for

def run():
    if not __debug__:raise RuntimeError('Run with all assertions enabled')
    results=TMP/'runs'
    for block,order in RUN_ORDER.items():
        sweep=block=='wheelmove'
        size,aa=(1440,8) if sweep or block=='wheel1440' else (2160,int(block[-1]))
        opt=['--sweep','--motion'] if sweep else ['--time','--driver-only']
        if size==2160:opt+=['--budget']
        env=dict(os.environ,BB_TRACK=PAD if sweep else 'magione',BB_HEIGHT=str(size),
                 BB_WIDTH=str(size*16//9),OR_MSAA=str(aa),OR_SECONDS='9')
        for num,key in enumerate(order,1):
            variant=VARIANTS[key]
            label=f'{block}-{num}-{variant}'
            path=results/label
            src=ORIGINAL if variant=='base' else TMP/variant
            if not path.exists():
                print('Starting',label,flush=True)
                p=subprocess.run([sys.executable,'-u',str(HERE/'bench.py'),variant,label,'--profile',*opt],
                     env=env,cwd=HERE,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
                if p.returncode:
                    print(p.stdout,flush=True)
                    p.check_returncode()
            done=read(path/'complete.json')
            assert done['restored'] and done['app_removed']
            ident=read(path/'identity.json')
            assert ident['car']==files(src) and ident['variant']==variant
            assert ident['audio']==({} if variant=='base' else files(app_for(src)))
            stats=read(path/'timings.json')['moving' if sweep else 'cockpit']
            if variant!='base':
                log=(path/'custom_shaders_patch.log').read_text(encoding='utf8',errors='replace')
                assert 'No tyre meshes found' not in log
                assert log.count('Benjamin27 Orion sample ')==7
            print(label,'mean %.3f ms, p99 %.3f ms, over 11.11 ms %d/%d'%(
                   stats['dt_mean'],stats['p99'],stats['over_11_11'],stats['n']),flush=True)
if __name__=='__main__':run()
