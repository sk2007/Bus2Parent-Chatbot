# nlp_engine.py
import subprocess
import re

MODEL_NAME = "deepseek-r1:8b"

def _run_ollama(prompt: str) -> str:
    result = subprocess.run(
        ["ollama", "run", MODEL_NAME],
        input=prompt,
        text=True,
        capture_output=True
    )
    return (result.stdout or "").strip()

def extract_sql(raw_response: str) -> str:
    """
    Extract SQL by taking everything after 'done thinking.'
    If marker is missing, fallback to regex search.
    """
    marker = "done thinking."
    if marker in raw_response.lower():
        # Take everything after 'done thinking.'
        sql = raw_response.lower().split(marker, 1)[1]
        return sql.strip()

    # failsafe
    match = re.search(r"(SELECT|INSERT|UPDATE|DELETE)\b[\s\S]*?;", raw_response, re.IGNORECASE)
    if match:
        return match.group(0).strip()

    return raw_response.strip()

def _normalize_sql(sql: str) -> str:
    """
    Fix common schema/column mismatches to your actual DB:
      drivers(id, name, phone)
      buses(id, bus_number, route, arrival_time, driver_id)
      parents(id, name, email)
      subscriptions(id, parent_id, bus_id)

    Examples fixed:
      - route = 'Bus 2'        -> bus_number = 2
      - drivers WHERE bus_id=2 -> JOIN buses ON b.driver_id = d.id WHERE b.bus_number = 2
      - parents WHERE bus_id   -> JOIN subscriptions ... WHERE b.bus_number = 2
      - arrival_time WHERE bus_id -> arrival_time WHERE bus_number
    """
    s = sql.strip().rstrip(";")

    s = re.sub(
        r"(route|bus_number)\s*=\s*'?\s*bus\s*(\d+)\s*'?",
        r"bus_number = \2",
        s,
        flags=re.I
    )

    m = re.search(r"select\s+name\s+from\s+parents\s+where\s+bus_id\s*=\s*(\d+)", s, flags=re.I)
    if m:
        n = m.group(1)
        return (
            "SELECT p.name "
            "FROM subscriptions s "
            "JOIN parents p ON s.parent_id = p.id "
            "JOIN buses b ON s.bus_id = b.id "
            f"WHERE b.bus_number = {n};"
        )

    m = re.search(r"select\s+name\s+from\s+drivers\s+where\s+bus_id\s*=\s*(\d+)", s, flags=re.I)
    if m:
        n = m.group(1)
        return (
            "SELECT d.name "
            "FROM buses b "
            "JOIN drivers d ON b.driver_id = d.id "
            f"WHERE b.bus_number = {n};"
        )

    m = re.search(
        r"select\s+name\s+from\s+drivers\s+where\s+bus_id\s*=\s*\(\s*select\s+id\s+from\s+buses\s+where\s+(?:route|bus_number)\s*=\s*'?[^)]*?(\d+)'?\s*\)\s*$",
        s,
        flags=re.I
    )
    if m:
        n = m.group(1)
        return (
            "SELECT d.name "
            "FROM buses b "
            "JOIN drivers d ON b.driver_id = d.id "
            f"WHERE b.bus_number = {n};"
        )

    m = re.search(r"select\s+arrival_time\s+from\s+buses\s+where\s+bus_id\s*=\s*(\d+)", s, flags=re.I)
    if m:
        n = m.group(1)
        return f"SELECT arrival_time FROM buses WHERE bus_number = {n};"

    s = re.sub(
        r"from\s+buses\s+where\s+route\s*=\s*'?\s*bus\s*(\d+)\s*'?",
        r"FROM buses WHERE bus_number = \1",
        s,
        flags=re.I
    )

    if not s.endswith(";"):
        s += ";"
    return s

def to_sql(user_input: str) -> str:
    """
    End-to-end: ask the model → extract SQL → normalize for our schema.
    """
    print("I made it to the prompt section!")
    prompt = f"""
        You translate user requests into SQL for this SQLite schema:

        CREATE TABLE drivers (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        phone TEXT
        );
        CREATE TABLE buses (
        id INTEGER PRIMARY KEY,
        bus_number TEXT NOT NULL,
        route TEXT,
        arrival_time TEXT,
        driver_id INTEGER
        );
        CREATE TABLE parents (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL
        );
        CREATE TABLE subscriptions (
        id INTEGER PRIMARY KEY,
        parent_id INTEGER,
        bus_id INTEGER
        );

        Rules:
        - For "Who drives Bus 2?" → SELECT d.name FROM buses b JOIN drivers d ON b.driver_id = d.id WHERE b.bus_number = 2;
        - For "List all parents subscribed to Bus 3" → SELECT p.name FROM subscriptions s JOIN parents p ON s.parent_id=p.id JOIN buses b ON s.bus_id=b.id WHERE b.bus_number=3;
        - For "Add parent John Doe with email john@example.com" → INSERT INTO parents (name,email) VALUES ('John Doe','john@example.com');
        - For "Subscribe John Doe to Bus 2" → INSERT INTO subscriptions (parent_id, bus_id) VALUES ((SELECT id FROM parents WHERE name='John Doe'), (SELECT id FROM buses WHERE bus_number=2));
        - For "Change Bus 2 arrival time to 9:30 AM" → UPDATE buses SET arrival_time='9:30 AM' WHERE bus_number=2;

        Return ONLY SQL. Absolutely no commentary, just the SQL Query(s).

        User: {user_input}
    """

    raw = _run_ollama(prompt)
    print("prompt has been run!")
    sql = extract_sql(raw)
    # sql = _normalize_sql(sql)
    return sql
