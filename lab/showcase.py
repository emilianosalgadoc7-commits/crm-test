"""Read-eval demo for a single local viewer. Replays bounded transcripts in fresh memory."""
import json
import os
import secrets
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from lab.core import BOTS, PROJECTS, InputError, app, canned, handle, setup

TOKEN = secrets.token_urlsafe(24)


def conversation(project, transcript):
    if project not in PROJECTS or not isinstance(transcript,list) or len(transcript)>40:
        raise InputError("Use a known project and at most 40 turns.")
    if not all(isinstance(t,str) and 0<len(t.strip())<=500 for t in transcript):
        raise InputError("Enter between 1 and 500 characters.")
    m = app(project)
    with closing(setup(project,":memory:")) as db:
        canned(db,m)
        return [handle(db,m,"demo",str(i),body) if project in BOTS else m.report(db,body)
                for i,body in enumerate(transcript)]


class Handler(BaseHTTPRequestHandler):
    def reply(self,code,kind,data):
        self.send_response(code)
        self.send_header("Content-Type",kind)
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path!="/":
            self.send_error(404)
            return
        meta=[{"id":n,"title":app(n).TITLE,"summary":app(n).SUMMARY,"commands":app(n).DEMO,
               "help":app(n).HELP,"kind":"Chatbot" if n in BOTS else "Data engine"} for n in PROJECTS]
        html=Path(__file__).with_name("showcase.html").read_text()
        self.reply(200,"text/html; charset=utf-8",html.replace("__PROJECTS__",json.dumps(meta)).replace("__TOKEN__",TOKEN).encode())

    def do_POST(self):
        if self.path!="/demo" or self.headers.get("X-Demo-Token")!=TOKEN:
            self.send_error(403)
            return
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=65536:
                raise InputError("Request exceeds demo limit.")
            data=json.loads(self.rfile.read(size))
            results=conversation(data["project"],data["transcript"])
        except (ValueError,TypeError,KeyError) as exc:
            self.reply(400,"application/json",json.dumps({"error":str(exc)}).encode())
        else:
            self.reply(200,"application/json",json.dumps({"responses":results}).encode())


if __name__=="__main__":
    port=int(os.getenv("DEMO_PORT","8765"))
    with HTTPServer(("127.0.0.1",port),Handler) as server:
        print(f"Open http://127.0.0.1:{port}/  (Ctrl+C to stop)",flush=True)
        server.serve_forever()
