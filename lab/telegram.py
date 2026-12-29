"""Opt-in private Telegram adapter. Local transcripts and tests never contact Telegram."""
import json
import os
import time
from urllib import error, request
from lab.core import InputError, handle


class TransportError(Exception):
    def __init__(self, code, delay=3):
        super().__init__(f"Telegram transport status {code}")
        self.code = code
        self.delay = delay


def wire(token, method, payload):
    req = request.Request(f"https://api.telegram.org/bot{token}/{method}",
                          data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
    try:
        with request.urlopen(req, timeout=45) as result:
            response = json.load(result)
    except error.HTTPError as exc:
        try:
            delay = json.load(exc).get("parameters",{}).get("retry_after",3)
        except (ValueError,AttributeError):
            delay = 3
        raise TransportError(exc.code,delay) from None
    except (OSError,ValueError):
        raise TransportError(503) from None
    if not response.get("ok"):
        raise TransportError(response.get("error_code",500))
    return response["result"]


def process(db,module,update,actors,api):
    msg = update.get("message",{})
    chat = msg.get("chat",{})
    sender = str(msg.get("from",{}).get("id",""))
    body = msg.get("text")
    if chat.get("type") != "private" or sender not in actors or not isinstance(body,str):
        return
    key = str(update["update_id"])
    if len(body)>4000 or not body.strip():
        reply = "Please send 1–4000 characters."
    else:
        reply = handle(db,module,actors[sender],"telegram:"+key,body)
    api("sendMessage", {"chat_id":chat["id"],"text":reply[:4000]})


def poll(db,module):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    try:
        actors = json.loads(os.environ.get("TELEGRAM_ACTORS","{}"))
    except ValueError:
        raise InputError("TELEGRAM_ACTORS must be a JSON object.") from None
    if (not token or not isinstance(actors,dict) or not actors or
        not all(k.isdecimal() and isinstance(v,str) and 0<len(v)<=160 for k,v in actors.items())
        or len(set(actors.values())) != len(actors)):
        raise InputError("Set a bot token and distinct Telegram ID to local actor mappings.")
    db.execute("CREATE TABLE IF NOT EXISTS telegram_cursor(id INTEGER PRIMARY KEY CHECK(id=1), value INTEGER NOT NULL)")
    offset = db.execute("SELECT COALESCE(MAX(value),0) FROM telegram_cursor").fetchone()[0]

    def api(method,payload):
        return wire(token,method,payload)

    while True:
        try:
            for update in api("getUpdates",{"offset":offset,"timeout":25,"allowed_updates":["message"]}):
                try:
                    process(db,module,update,actors,api)
                except TransportError as exc:
                    if exc.code != 403:
                        raise
                    # A recipient blocked their bot. Advance this update only.
                offset = update["update_id"]+1
                db.execute("INSERT INTO telegram_cursor VALUES(1,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value",(offset,))
        except TransportError as exc:
            if exc.code != 429 and exc.code < 500:
                raise InputError(str(exc)) from None
            time.sleep(max(1,exc.delay))
