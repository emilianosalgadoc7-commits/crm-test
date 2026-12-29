import argparse
import csv
import sqlite3
import sys
import uuid
from contextlib import closing
from pathlib import Path
from lab.core import BOTS, PROJECTS, InputError, app, canned, handle, setup
from lab.files import export_sales, import_csv


def main():
    parser = argparse.ArgumentParser(description="Chat & Data Lab • Python 3.10+, SQLite 3.35+ with FTS5")
    parser.add_argument("project",choices=PROJECTS)
    parser.add_argument("action", choices=("demo","init","chat","ask","import","export","telegram"))
    parser.add_argument("arguments",nargs="*")
    parser.add_argument("--db",type=Path)
    parser.add_argument("--actor",default="demo")
    parser.add_argument("--event", help="Replay a locally submitted chat message by ID")
    args = parser.parse_args()
    module = app(args.project)
    if args.action != "demo" and args.db is None:
        parser.error("set --db PATH for persistent commands")
    if args.action in ("chat","telegram") and args.project not in BOTS:
        parser.error("use ask for a data-engine query")
    if args.action == "export" and args.project != "quote_desk":
        parser.error("sales export is available for quote_desk")
    with closing(setup(args.project,":memory:" if args.action == "demo" else args.db)) as db:
        def answer(body,event=None):
            if args.project in BOTS:
                return handle(db,module,args.actor,event or "cli:"+uuid.uuid4().hex,body)
            return module.report(db,body)
        if args.action in ("demo","init"):
            canned(db,module)
            if args.action == "demo":
                for i,text in enumerate(module.DEMO):
                    print(f"> {text}\n{answer(text, str(i))}\n")
            else:
                print(f"Prepared {args.db}")
        elif args.action == "ask":
            print(answer(" ".join(args.arguments),args.event))
        elif args.action == "chat":
            print(module.HELP)
            while True:
                try:
                    text=input("> ").strip()
                except EOFError:
                    break
                if text.lower() in {"/quit","/exit"}:
                    break
                if text:
                    print(answer(text))
        elif args.action == "import":
            if len(args.arguments)!=1:
                parser.error("supply one CSV filename")
            with open(args.arguments[0],newline="",encoding="utf-8-sig") as stream:
                seen,changed = import_csv(db,module,stream)
            print(f"Read {seen} records; changed {changed}.")
        elif args.action == "export":
            export_sales(db,sys.stdout)
        elif args.action == "telegram":
            from lab.telegram import poll
            poll(db,module)


if __name__ == "__main__":
    try:
        main()
    except (InputError,sqlite3.Error,OSError,csv.Error) as exc:
        sys.exit(str(exc))
