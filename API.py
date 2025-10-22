# main.py
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt

# --- CONFIGURATION ---
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "smart_inventory_f8ui"
DB_USER = "rehaan"
DB_PASSWORD = "ZnG4OPK2pNo3NOfgfOTPyRjzD6KzWW6r"

# --- CONNECT TO POSTGRES ---
def get_db():
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
    )
    return conn

# --- FASTAPI INIT ---
app = FastAPI()

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---
class User(BaseModel):
    username: str
    password: str

class InventoryItem(BaseModel):
    pname: str
    category: str
    qty: int
    price: float
    expiry: Optional[str] = None

# --- USER AUTH ROUTES ---
@app.post("/register")
def register(user: User):
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT * FROM users WHERE username=%s", (user.username,))
    existing = cur.fetchone()
    if existing:
        cur.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Username already exists")

    hashed_pw = bcrypt.hashpw(user.password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (user.username, hashed_pw))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "User registered successfully"}

@app.post("/login")
def login(user: User):
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM users WHERE username=%s", (user.username,))
    db_user = cur.fetchone()
    cur.close()
    conn.close()

    if not db_user or not bcrypt.checkpw(user.password.encode('utf-8'), db_user['password'].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    return {"message": f"Welcome {user.username}"}

# --- INVENTORY ROUTES ---
@app.get("/inventory", response_model=List[InventoryItem])
def get_inventory():
    conn = get_db()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM inventory ORDER BY id DESC")
    items = cur.fetchall()
    cur.close()
    conn.close()
    return items

@app.post("/inventory")
def add_inventory(item: InventoryItem):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO inventory (pname, category, qty, price, expiry) VALUES (%s, %s, %s, %s, %s)",
        (item.pname, item.category, item.qty, item.price, item.expiry)
    )
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Item added successfully"}

@app.put("/inventory/{item_id}")
def update_inventory(item_id: int, item: InventoryItem):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "UPDATE inventory SET pname=%s, category=%s, qty=%s, price=%s, expiry=%s WHERE id=%s",
        (item.pname, item.category, item.qty, item.price, item.expiry, item_id)
    )
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Item updated successfully"}

@app.delete("/inventory/{item_id}")
def delete_inventory(item_id: int):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM inventory WHERE id=%s", (item_id,))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Item deleted successfully"}
