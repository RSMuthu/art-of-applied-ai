"""Production problem 3: a stream that arrives all at once behind nginx.

Needs nginx on your PATH (brew install nginx, or apt install nginx).
"""

import asyncio
import shutil
import subprocess
import sys
import tempfile
import threading
import time

import httpx
import uvicorn
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.sse import EventSourceResponse

app = FastAPI()


async def words():  # stands in for a model: eight words, four a second
    for n in range(8):
        yield f"data: word {n}\n\n"
        await asyncio.sleep(0.25)


@app.get("/plain")
def plain():
    return StreamingResponse(words(), media_type="text/event-stream")


@app.get("/sse", response_class=EventSourceResponse)
async def sse():  # FastAPI adds the header X-Accel-Buffering: no
    async for word in words():
        yield word


CONFIG = """
daemon off; pid {dir}/pid; error_log {dir}/error.log;
events {{}}
http {{
  access_log off; client_body_temp_path {dir}/body; proxy_temp_path {dir}/proxy;
  fastcgi_temp_path {dir}/f; uwsgi_temp_path {dir}/u; scgi_temp_path {dir}/s;
  server {{ listen 127.0.0.1:8011;
    location / {{ proxy_pass http://127.0.0.1:8010; }} }}
  server {{ listen 127.0.0.1:8012; gzip on; gzip_types text/event-stream;
    location / {{ proxy_pass http://127.0.0.1:8010; }} }}
}}"""


def first_and_last(url):
    start = time.perf_counter()
    with httpx.stream("GET", url, timeout=10) as r:
        times = [time.perf_counter() - start for _ in r.iter_raw()]
    return f"first bytes {times[0]:.2f}s, last {times[-1]:.2f}s"


if __name__ == "__main__":
    if not shutil.which("nginx"):
        sys.exit("nginx is not installed")
    server = uvicorn.Server(uvicorn.Config(app, port=8010, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    with tempfile.TemporaryDirectory() as folder:
        config = f"{folder}/nginx.conf"
        with open(config, "w") as f:
            f.write(CONFIG.format(dir=folder))
        nginx = subprocess.Popen(["nginx", "-p", folder, "-c", config],
                                 stderr=subprocess.DEVNULL)
        time.sleep(1)
        for name, port in (("no proxy", 8010), ("nginx, defaults", 8011),
                           ("nginx, gzip on", 8012)):
            for path in ("/plain", "/sse"):
                result = first_and_last(f"http://127.0.0.1:{port}{path}")
                print(f"{name:16} {path:7} {result}")
        nginx.terminate()
        nginx.wait()
