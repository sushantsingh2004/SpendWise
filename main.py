import csv
import datetime as dt
import io
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from database import get_connection, init_db
from models import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    TransactionCreate,
    TransactionUpdate,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app):
    init_db()          # Runs once when the server starts
    yield


app = FastAPI(title="SpendWise", lifespan=lifespan)


@app.exception_handler(sqlite3.Error)
def database_error_handler(request: Request, error: sqlite3.Error):
    print("Database error:", error)
    return JSONResponse(status_code=500, content={"detail": "A database error occurred"})


# ---------- Helper functions ----------

def fetch_transactions(transaction_type=None, category=None,
                       date_from=None, date_to=None, search=None):
    """Return transactions that match the filters, newest first."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, "Start date cannot be after end date")

    query = "SELECT * FROM transactions WHERE 1 = 1"
    values = []

    # The ? marks keep user input separate from SQL (prevents SQL injection)
    if transaction_type:
        query += " AND type = ?"
        values.append(transaction_type)
    if category:
        query += " AND category = ?"
        values.append(category)
    if date_from:
        query += " AND date >= ?"
        values.append(date_from.isoformat())
    if date_to:
        query += " AND date <= ?"
        values.append(date_to.isoformat())
    if search:
        query += " AND (description LIKE ? OR category LIKE ?)"
        values.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY date DESC, id DESC"

    with get_connection() as connection:
        rows = connection.execute(query, values).fetchall()

    return [dict(row) for row in rows]


def find_transaction(connection, transaction_id):
    """Return one transaction, or a 404 error if it does not exist."""
    row = connection.execute(
        "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
    ).fetchone()

    if row is None:
        raise HTTPException(404, "Transaction not found")
    return dict(row)


# ---------- Categories ----------

@app.get("/api/categories")
def get_categories():
    return {"income": INCOME_CATEGORIES, "expense": EXPENSE_CATEGORIES}


# ---------- Transactions ----------

@app.get("/api/transactions")
def list_transactions(
    transaction_type: Optional[Literal["income", "expense"]] = Query(None, alias="type"),
    category: Optional[str] = None,
    date_from: Optional[dt.date] = None,
    date_to: Optional[dt.date] = None,
    search: Optional[str] = Query(None, max_length=100),
):
    return fetch_transactions(transaction_type, category, date_from, date_to, search)


@app.get("/api/income")
def list_income():
    return fetch_transactions(transaction_type="income")


@app.get("/api/expenses")
def list_expenses():
    return fetch_transactions(transaction_type="expense")


@app.get("/api/transactions/{transaction_id}")
def get_transaction(transaction_id: int):
    with get_connection() as connection:
        return find_transaction(connection, transaction_id)


@app.post("/api/transactions", status_code=201)
def add_transaction(transaction: TransactionCreate):
    data = transaction.model_dump(mode="json")

    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO transactions (type, amount, category, date, description) "
            "VALUES (:type, :amount, :category, :date, :description)",
            data,
        )
        return find_transaction(connection, cursor.lastrowid)


@app.put("/api/transactions/{transaction_id}")
def edit_transaction(transaction_id: int, transaction: TransactionUpdate):
    data = transaction.model_dump(mode="json")
    data["id"] = transaction_id

    with get_connection() as connection:
        find_transaction(connection, transaction_id)
        connection.execute(
            "UPDATE transactions SET type = :type, amount = :amount, "
            "category = :category, date = :date, description = :description "
            "WHERE id = :id",
            data,
        )
        return find_transaction(connection, transaction_id)


@app.delete("/api/transactions/{transaction_id}")
def delete_transaction(transaction_id: int):
    with get_connection() as connection:
        find_transaction(connection, transaction_id)
        connection.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    return {"message": "Transaction deleted"}


# ---------- Summaries ----------

@app.get("/api/summary/monthly")
def monthly_summary():
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT substr(date, 1, 7) AS month,
                   SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) AS income,
                   SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) AS expense
            FROM transactions
            GROUP BY month
            ORDER BY month
            """
        ).fetchall()

    return [
        {
            "month": row["month"],
            "income": round(row["income"], 2),
            "expense": round(row["expense"], 2),
            "balance": round(row["income"] - row["expense"], 2),
        }
        for row in rows
    ]


@app.get("/api/dashboard")
def dashboard():
    transactions = fetch_transactions()

    income = sum(t["amount"] for t in transactions if t["type"] == "income")
    expense = sum(t["amount"] for t in transactions if t["type"] == "expense")

    by_category = {}
    for t in transactions:
        if t["type"] == "expense":
            by_category[t["category"]] = by_category.get(t["category"], 0) + t["amount"]

    return {
        "total_income": round(income, 2),
        "total_expense": round(expense, 2),
        "balance": round(income - expense, 2),
        "expense_by_category": {name: round(total, 2) for name, total in by_category.items()},
        "recent_transactions": transactions[:5],
    }


# ---------- CSV export ----------

@app.get("/api/export/csv")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "Type", "Category", "Amount", "Description"])

    for t in fetch_transactions():
        description = t["description"]
        # Stop Excel from running a description as a formula
        if description.startswith(("=", "+", "-", "@")):
            description = "'" + description
        writer.writerow(
            [t["id"], t["date"], t["type"], t["category"], t["amount"], description]
        )

    return Response(
        content="\ufeff" + output.getvalue(),   # Helps Excel read ₹ and other symbols
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="spendwise.csv"'},
    )


# ---------- Frontend ----------

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


# Served from the root so the service worker can control the whole app
@app.get("/service-worker.js")
def service_worker():
    return FileResponse(STATIC_DIR / "service-worker.js", media_type="application/javascript")