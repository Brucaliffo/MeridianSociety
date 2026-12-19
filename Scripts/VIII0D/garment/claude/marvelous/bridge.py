# Runs inside Marvelous Designer (Python editor): executes job files dropped in bridge/ and writes <job>.out.
import os, time, traceback, io, contextlib
J = 'C:/Users/User/Documents/ChatGPT/MeridianSociety/Saved/ClaudeWardrobe/marvelous/bridge'
G = {'__name__': 'mdjob'}
open(J + '/ALIVE', 'w').write(time.ctime())
while not os.path.exists(J + '/STOP'):
    for f in sorted(os.listdir(J)):
        if not f.endswith('.py'): continue
        p = J + '/' + f; code = open(p, encoding='utf-8').read(); os.replace(p, p + '.done')
        buf = io.StringIO(); t = time.time()
        try:
            with contextlib.redirect_stdout(buf): exec(compile(code, f, 'exec'), G)
            res = 'OK %.1fs\n' % (time.time() - t)
        except Exception:
            res = 'ERR\n' + traceback.format_exc()
        open(p[:-3] + '.out', 'w', encoding='utf-8').write(res + buf.getvalue())
    open(J + '/ALIVE', 'w').write(time.ctime())
    time.sleep(0.5)
os.remove(J + '/STOP')
