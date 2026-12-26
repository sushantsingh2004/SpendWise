import datetime as dt

from database import get_connection, init_db
from models import TransactionCreate

# (days ago, type, amount, category, description)
SAMPLES = [
    (65, "income", 30000, "Salary", "Sample salary"),
    (62, "expense", 6500, "Bills", "Sample rent share"),
    (50, "expense", 2200, "Food", "Sample groceries"),
    (35, "income", 30000, "Salary", "Sample salary"),
    (33, "expense", 6500, "Bills", "Sample rent share"),
    (25, "expense", 1800, "Travel", "Sample train ticket"),
    (20, "income", 5000, "Freelancing", "Sample website work"),
    (12, "expense", 2500, "Shopping", "Sample clothes"),
    (5, "income", 30000, "Salary", "Sample salary"),
    (4, "expense", 1200, "Education", "Sample course books"),
    (2, "expense", 650, "Health", "Sample medicines"),
    (0, "expense", 180, "Food", "Sample lunch"),
]


def seed():
    init_db()

    with get_connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]

        if count > 0:
            print("Database already has data. No samples added.")
            return

        for days_ago, kind, amount, category, description in SAMPLES:
            # Validate each sample with the same rules as real data
            transaction = TransactionCreate(
                type=kind,
                amount=amount,
                category=category,
                date=dt.date.today() - dt.timedelta(days=days_ago),
                description=description,
            )
            connection.execute(
                "INSERT INTO transactions (type, amount, category, date, description) "
                "VALUES (:type, :amount, :category, :date, :description)",
                transaction.model_dump(mode="json"),
            )

    print(f"Added {len(SAMPLES)} sample transactions.")


if __name__ == "__main__":
    seed()