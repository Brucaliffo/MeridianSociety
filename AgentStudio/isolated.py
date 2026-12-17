import runpy
import sys
import json
from pathlib import Path
import studio

if __name__ == "__main__":
    import subprocess
    from http.server import ThreadingHTTPServer
    studio.url = "http://127.0.0.1:18089"
    studio.cfg["generation"]["timeout_s"] = 180
    with ThreadingHTTPServer(("127.0.0.1",8765),studio.Handler) as http:
        server = studio.server
        with open("isolated.log","w") as log:
            with subprocess.Popen([str(studio.exe),"-m",str(studio.weights),"--host","127.0.0.1",
                    "--port","18089","-c",str(server["ctx"]),"-np",str(server["parallel"]),
                    "-ngl","0","-t","4","-tb","4",*server["extra"].split()],
                    stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS) as proc:
                http.timeout = 1
                try:
                    while proc.poll() is None:
                        http.handle_request()
                finally:
                    if proc.poll() is None:
                        proc.terminate()
