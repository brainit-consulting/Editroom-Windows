"""Local, opt-in request queue shared by the editor and MCP adapter."""
from storage import settings_root
import json, os, sqlite3, time, uuid
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def db():
    folder=Path(os.environ.get('EDITROOM_BRIDGE_DIR') or settings_root())
    folder.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(folder/'agent.sqlite',timeout=2)
    try:
        with con:
            con.execute('CREATE TABLE IF NOT EXISTS owner (id INTEGER PRIMARY KEY, token TEXT, seen REAL)')
            con.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, token TEXT, deadline REAL, request TEXT, result TEXT)')
            yield con
    finally:
        con.close()

def enable():
    token=uuid.uuid4().hex
    with db() as c:
        c.execute('DELETE FROM jobs')
        c.execute('REPLACE INTO owner VALUES (1,?,?)',(token,time.time()))
    return token

def disable(token):
    with db() as c:
        c.execute('DELETE FROM owner WHERE token=?',(token,))
        c.execute('DELETE FROM jobs WHERE token=?',(token,))

def request(action,**params):
    key=uuid.uuid4().hex
    deadline=time.time()+90
    with db() as c:
        row=c.execute('SELECT token FROM owner WHERE seen>?',(time.time()-5,)).fetchone()
        if not row:raise ValueError('Open ReelChisel and enable access under Agents.')
        c.execute('INSERT INTO jobs VALUES (?,?,?,?,NULL)',(key,row[0],deadline,json.dumps([action,params])))
    while time.time()<deadline:
        time.sleep(.15)
        with db() as c:
            result=c.execute('SELECT result FROM jobs WHERE id=?',(key,)).fetchone()
            if not result:raise ValueError('Editor disconnected')
            if result[0]:
                c.execute('DELETE FROM jobs WHERE id=?',(key,))
                return json.loads(result[0])
    raise TimeoutError('Editor did not respond. Inspect the timeline before retrying.')

def poll(token,handle):
    with db() as c:
        if not c.execute('UPDATE owner SET seen=? WHERE token=?',(time.time(),token)).rowcount:return False
        c.execute('DELETE FROM jobs WHERE deadline<?',(time.time(),))
        row=c.execute('SELECT id,deadline,request FROM jobs WHERE token=? AND result IS NULL ORDER BY rowid LIMIT 1',(token,)).fetchone()
    if row:
        try:
            action,params=json.loads(row[2])
            result=handle(action,params,row[1])
        except Exception as exc:
            result={'error':str(exc)}
        with db() as c:
            c.execute('UPDATE jobs SET result=? WHERE id=?',(json.dumps(result),row[0]))
    return True
