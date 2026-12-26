import sqlite3
from contextlib import contextmanager
from pathlib import Path

# The database file is created in the same folder as this Python file
DATABASE_PATH = Path(__file__).resolve().parent / "spendwise.db"


@contextmanager
def get_connection():
    """Open a database connection, then save and close it safely."""
    connection = sqlite3.connect(DATABASE_PATH)

    # Lets us read columns by name, for example row["amount"]
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()      # Save changes if everything worked
    except Exception:
        connection.rollback()    # Undo changes if something failed
        raise
    finally:
        connection.close()       # Always close the connection


def init_db():
    """Create the table if it does not exist. Existing data is never deleted."""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                type        TEXT    NOT NULL CHECK (type IN ('income', 'expense')),
                amount      REAL    NOT NULL CHECK (amount > 0),
                category    TEXT    NOT NULL,
                date        TEXT    NOT NULL,
                description TEXT    NOT NULL DEFAULT ''
            )
            """
        )

        # An index makes searching and sorting by date faster
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_transactions_date "
            "ON transactions (date)"
        )


# This part runs only when you run "python database.py" directly
if __name__ == "__main__":
    init_db()
    print(f"Database is ready at: {DATABASE_PATH}")