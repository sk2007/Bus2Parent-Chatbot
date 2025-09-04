# main.py
from fastapi import FastAPI, Request
import sqlite3
import re
from nlp_engine import to_sql

app = FastAPI()

DB_PATH = "school_transport.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _is_safe_sql(sql: str) -> str:
    """
    Validate the SQL.
    - Allow SELECT queries (read)
    - Allow INSERT into parents, buses, subscriptions
    - Allow UPDATE only for buses.arrival_time (rescheduling)
    Block DROP/DELETE/ALTER/etc.
    """
    sql_l = sql.lower().strip()

    if sql_l.startswith("select"):
        return "select"

    if sql_l.startswith("insert"):
        if re.search(r"into\s+(parents|buses|subscriptions)\b", sql_l):
            return "insert"

    if sql_l.startswith("update"):
        if re.search(r"\bupdate\s+buses\s+set\s+arrival_time\b", sql_l):
            return "update"

    return None

@app.post("/chat")
async def chat(request: Request):
    data = await request.json()
    user_query = data.get("query", "").strip()

    try:
        sql = to_sql(user_query)
    except Exception as e:
        return {"response": f"Failed to generate SQL: {e}"}

    op_type = _is_safe_sql(sql)
    if not op_type:
        return {"response": "Query blocked for safety.", "sql": sql}

    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(sql)

        if op_type == "select":
            rows = cur.fetchall()
            results = [dict(r) for r in rows]
            return {"response": results or "No results found.", "sql": sql}

        elif op_type in ("insert", "update"):
            conn.commit()
            return {"response": "✅ Database updated successfully.", "sql": sql}

    except Exception as e:
        return {"response": f"Error running query: {e}", "sql": sql}
    finally:
        try:
            conn.close()
        except:
            pass


'''from fastapi import FastAPI, Request
import sqlite3
import re
from nlp_engine import to_sql

app = FastAPI()

DB_PATH = "school_transport.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def _is_safe_select(sql: str) -> bool:
    """
    Allow only SELECTs that reference known tables. Block writes/destructive ops.
    """
    if not re.match(r"^\s*select\b", sql, flags=re.I):
        return False
    banned = ["drop", "delete", "update", "insert", "alter", "truncate", "attach", "detach", "pragma"]
    if any(b in sql.lower() for b in banned):
        return False

    allowed_tables = {"drivers", "buses", "parents", "subscriptions"}
    mentioned = set(re.findall(r"\bfrom\s+([a-z_]+)|\bjoin\s+([a-z_]+)", sql, flags=re.I))
    
    mentioned = {t.lower() for tup in mentioned for t in tup if t}
    return mentioned.issubset(allowed_tables) if mentioned else True

@app.post("/chat")
async def chat(request: Request):
    data = await request.json()
    user_query = data.get("query", "").strip()

    try:
        sql = to_sql(user_query)
    except Exception as e:
        return {"response": f"Failed to generate SQL: {e}"}

    if not _is_safe_select(sql):
        return {"response": "Query blocked for safety.", "sql": sql}

    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        if not results:
            return {"response": "No results found.", "sql": sql}
        return {"response": results, "sql": sql}
    except Exception as e:
        return {"response": f"Error running query: {e}", "sql": sql}
    finally:
        try:
            conn.close()
        except:
            pass
'''