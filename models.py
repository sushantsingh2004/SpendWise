import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# The allowed categories for each transaction type
EXPENSE_CATEGORIES = [
    "Food", "Travel", "Shopping", "Education", "Bills", "Health", "Others"
]
INCOME_CATEGORIES = ["Salary", "Freelancing", "Business", "Others"]


class TransactionCreate(BaseModel):
    """The data needed to add a new transaction."""

    # Remove extra spaces from the start and end of text
    model_config = ConfigDict(str_strip_whitespace=True)

    type: Literal["income", "expense"]
    amount: float = Field(ge=0.01, le=1_000_000_000, allow_inf_nan=False)
    category: str
    date: dt.date                # Must be a real date, written as YYYY-MM-DD
    description: str = Field(default="", max_length=200)

    @field_validator("amount")
    @classmethod
    def round_amount(cls, value):
        """Keep only 2 decimal places."""
        return round(value, 2)

    @model_validator(mode="after")
    def check_category(self):
        """Make sure the category matches the transaction type."""
        if self.type == "income":
            allowed = INCOME_CATEGORIES
        else:
            allowed = EXPENSE_CATEGORIES

        if self.category not in allowed:
            raise ValueError(f"'{self.category}' is not a valid {self.type} category")
        return self


class TransactionUpdate(TransactionCreate):
    """Editing a transaction follows the same rules as adding one."""


# This part runs only when you run "python models.py" directly
if __name__ == "__main__":
    from pydantic import ValidationError

    good = TransactionCreate(
        type="expense",
        amount=250.50,
        category="Food",
        date="2026-12-26",
        description="  Lunch  ",
    )
    print("Accepted:", good.model_dump(mode="json"))

    bad_examples = [
        {"type": "expense", "amount": -5, "category": "Food", "date": "2026-12-26"},
        {"type": "expense", "amount": 100, "category": "Salary", "date": "2026-12-26"},
    ]

    for example in bad_examples:
        try:
            TransactionCreate(**example)
        except ValidationError as error:
            print("Rejected:", error.errors()[0]["msg"])