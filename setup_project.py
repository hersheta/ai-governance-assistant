"""Run once: python setup_project.py   (safe to run again)

1. Makes a private Python environment (.venv) and installs the libraries
2. Creates your .env file
3. Downloads the rule PDFs listed in countries/*/pack.yaml
4. Starts the vector database, if Docker is running
"""
import os
import shutil
import subprocess
import sys
import urllib.request
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def is_pdf(path):
    return path.exists() and path.read_bytes()[:5] == b"%PDF-"


def install():
    if sys.version_info < (3, 10):
        sys.exit("Please install Python 3.10 or newer, then run this again.")
    if not PY.exists():
        venv.create(ROOT / ".venv", with_pip=True)
    subprocess.run([PY, "-m", "pip", "install", "-q", "-r", ROOT / "requirements.txt"], check=True)
    print("OK    Libraries installed")
    if not (ROOT / ".env").exists():
        shutil.copy(ROOT / ".env.example", ROOT / ".env")
    print("OK    .env file ready")


def download():
    import yaml
    todo = 0
    for pack in sorted((ROOT / "countries").glob("*/pack.yaml")):
        for doc in yaml.safe_load(pack.read_text(encoding="utf-8"))["documents"]:
            path = ROOT / doc["file"]
            if not is_pdf(path):
                try:
                    req = urllib.request.Request(
                        doc.get("download", doc["source"]),
                        headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "eng",
                                 "Accept": doc.get("download_type", "application/pdf")})
                    data = urllib.request.urlopen(req, timeout=60).read()
                    if data[:5] == b"%PDF-":
                        path.write_bytes(data)
                except Exception:
                    pass
            if is_pdf(path):
                print(f"OK    {doc['name']}")
            else:
                todo += 1
                print(f"TODO  {doc['name']}: open this link in your browser\n"
                      f"        {doc['source']}\n      and save it as {doc['file']}")
    return todo


def connect_db():
    import psycopg
    from dotenv import dotenv_values
    with psycopg.connect(dotenv_values(ROOT / ".env")["DATABASE_URL"], connect_timeout=10) as con:
        con.execute("CREATE EXTENSION IF NOT EXISTS vector")
        version = con.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()[0]
    print(f"OK    Vector database running (pgvector {version})")


def start_db():
    try:
        connect_db()  # already running, for example through Homebrew
        return 0
    except Exception:
        pass
    try:
        subprocess.run(["docker", "compose", "up", "-d", "--wait"], cwd=ROOT, check=True)
        connect_db()
        return 0
    except Exception as e:
        print("TODO  Vector database: start Postgres (brew services start postgresql@18)\n"
              "      or open Docker Desktop, then run this again\n"
              f"      ({type(e).__name__})")
        return 1


if __name__ == "__main__":
    if "--inside" in sys.argv:
        left = download() + start_db()
        print("\nAll ready." if not left else f"\n{left} thing(s) left, marked TODO above.")
    else:
        install()
        sys.exit(subprocess.run([PY, __file__, "--inside"]).returncode)
