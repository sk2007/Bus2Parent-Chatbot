import sqlite3
from nlp_engine import interpret_query
import re

DB_PATH = "school_transport.db"

def execute_command(command: dict) -> str:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    action = command.get("action")

    if action == "get_all_buses":
        c.execute("SELECT bus_number, route, arrival_time FROM buses")
        buses = c.fetchall()
        return "\n".join([f"Bus {b[0]} - {b[1]} arrives at {b[2]}" for b in buses])

    elif action == "get_driver":
        bus_number = command.get("bus_number")
        c.execute("""
            SELECT d.name FROM buses b
            JOIN drivers d ON b.driver_id = d.id
            WHERE b.bus_number = ?
        """, (bus_number,))
        row = c.fetchone()
        return f"Driver of Bus {bus_number}: {row[0]}" if row else "Bus not found."

    elif action == "get_arrival_time":
        bus_number = command.get("bus_number")
        c.execute("SELECT arrival_time FROM buses WHERE bus_number = ?", (bus_number,))
        row = c.fetchone()
        return f"Bus {bus_number} arrives at {row[0]}" if row else "Bus not found."

    elif action == "subscribe":
        parent_name = command.get("parent_name")
        bus_number = command.get("bus_number")

        c.execute("SELECT id FROM parents WHERE name = ?", (parent_name,))
        parent = c.fetchone()
        if not parent:
            return "Parent not found."
        parent_id = parent[0]

        c.execute("SELECT id FROM buses WHERE bus_number = ?", (bus_number,))
        bus = c.fetchone()
        if not bus:
            return "Bus not found."
        bus_id = bus[0]

        c.execute("INSERT INTO subscriptions (parent_id, bus_id) VALUES (?, ?)", (parent_id, bus_id))
        conn.commit()
        return f"{parent_name} has been subscribed to Bus {bus_number}."

    elif action == "list_subscribers":
        bus_number = command.get("bus_number")
        c.execute("""
            SELECT p.name FROM subscriptions s
            JOIN parents p ON s.parent_id = p.id
            JOIN buses b ON s.bus_id = b.id
            WHERE b.bus_number = ?
        """, (bus_number,))
        rows = c.fetchall()
        if not rows:
            return "No parents subscribed."
        return "\n".join([f"- {row[0]}" for row in rows])

    else:
        return "Sorry, I couldn't interpret that command."

def get_response(user_input: str) -> str:
    # Step 1: Try DeepSeek
    command = interpret_query(user_input)
    if command.get("action") != "unknown":
        return execute_command(command)

    # Step 2: Fallback to regex
    return "Fallback: " + user_input



'''
import sqlite3
import re

DB_PATH = "school_transport.db"

def get_response(user_input: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    user_input = user_input.lower()

    # Show all buses
    if "all buses" in user_input:
        c.execute("SELECT bus_number, route, arrival_time FROM buses")
        buses = c.fetchall()
        return "\n".join([f"Bus {b[0]} - {b[1]} arrives at {b[2]}" for b in buses])
    
    # Who drives bus X?
    elif "who drives bus" in user_input:
        match = re.search(r"bus\s+(\d+)", user_input)
        if not match:
            return "Please specify a valid bus number."
        bus_number = match.group(1)

        c.execute("""
            SELECT d.name FROM buses b
            JOIN drivers d ON b.driver_id = d.id
            WHERE b.bus_number = ?
        """, (bus_number,))
        row = c.fetchone()
        return f"Driver of Bus {bus_number}: {row[0]}" if row else "Bus not found."

    # What time does bus X arrive?
    elif "what time does bus" in user_input:
        match = re.search(r"bus\s+(\d+)", user_input)
        if not match:
            return "Please specify a valid bus number."
        bus_number = match.group(1)

        c.execute("SELECT arrival_time FROM buses WHERE bus_number = ?", (bus_number,))
        row = c.fetchone()
        return f"Bus {bus_number} arrives at {row[0]}" if row else "Bus not found."

     # List parents subscribed to bus X  (put this BEFORE the subscribe block!)
    elif "list all parents subscribed to bus" in user_input:
        match = re.search(r"bus\s+(\d+)", user_input)
        if not match:
            return "Please specify a valid bus number."
        bus_number = match.group(1)

        c.execute("""
            SELECT p.name FROM subscriptions s
            JOIN parents p ON s.parent_id = p.id
            JOIN buses b ON s.bus_id = b.id
            WHERE b.bus_number = ?
        """, (bus_number,))
        rows = c.fetchall()
        if not rows:
            return "No parents subscribed."
        return "\n".join([f"- {row[0]}" for row in rows])

    # Subscribe parent to bus X
    elif "subscribe" in user_input and "to bus" in user_input:
        # Extract parent name
        name_match = re.search(r"subscribe\s+(.+?)\s+to bus", user_input)
        bus_match = re.search(r"bus\s+(\d+)", user_input)

        if not name_match or not bus_match:
            return "Please specify both a parent name and a bus number."

        name = name_match.group(1).title()
        bus_number = bus_match.group(1)

        # Get parent ID
        c.execute("SELECT id FROM parents WHERE name = ?", (name,))
        parent = c.fetchone()
        if not parent:
            return "Parent not found."
        parent_id = parent[0]

        # Get bus ID
        c.execute("SELECT id FROM buses WHERE bus_number = ?", (bus_number,))
        bus = c.fetchone()
        if not bus:
            return "Bus not found."
        bus_id = bus[0]

        # Insert subscription
        c.execute("INSERT INTO subscriptions (parent_id, bus_id) VALUES (?, ?)", (parent_id, bus_id))
        conn.commit()
        return f"{name} has been subscribed to Bus {bus_number}."

    # Fallback
    else:
        return "Sorry, I didn't understand that command."

'''