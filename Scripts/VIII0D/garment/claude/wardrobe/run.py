# runner: blender -b --python run.py -- <outfit> <body> [stages...]
#   stages: build (draft+sew, saves pieces), view (workbench preview)
import sys, os, json, time, importlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wlib, drafts
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
outfit, bodyname = args[0], args[1]; stages = args[2:] or ['build', 'view']
LOG = open(os.path.join(wlib.OUT, 'log_%s_%s.txt' % (outfit, bodyname)), 'a')
def log(*a):
    LOG.write(time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a) + '\n'); LOG.flush()
mod = importlib.import_module('outfit_' + outfit)
if 'build' in stages:
    t = time.time(); body = wlib.Body(bodyname); log('body', bodyname, {k: round(v, 1) for k, v in body.M.items()})
    mod.build(body, log, only=[s[5:] for s in stages if s.startswith('only=')])
    log('build done', round(time.time() - t))
if 'view' in stages:
    import view
    view.preview(outfit, bodyname, mod.PIECES)
