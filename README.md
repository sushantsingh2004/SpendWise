\# SpendWise – Personal Expense Tracker



A mobile-first Progressive Web App (PWA) for tracking income and expenses.



\## Features



\- Add, edit and delete income and expense transactions

\- Dashboard with total income, total expenses and balance

\- Monthly summary and interactive charts

\- Search, plus filters by type, category and date

\- CSV export

\- Installable as an app, with view-only offline access

\- Input validation on the server



\## Technologies



\- \*\*Backend:\*\* Python, FastAPI, Pydantic

\- \*\*Database:\*\* SQLite

\- \*\*Frontend:\*\* HTML, CSS, JavaScript, Chart.js

\- \*\*PWA:\*\* Web App Manifest, Service Worker



\## Run locally (Windows PowerShell)



```powershell

python -m venv myenv

.\\myenv\\Scripts\\python.exe -m pip install -r requirements.txt

.\\myenv\\Scripts\\python.exe -m uvicorn main:app --reload

```



Then open http://127.0.0.1:8000. API documentation is at http://127.0.0.1:8000/docs.



\## Project structure



| File | Purpose |

|---|---|

| `main.py` | API routes and frontend serving |

| `database.py` | SQLite connection and table setup |

| `models.py` | Data validation |

| `seed\_demo.py` | Sample data for an empty demo database |

| `make\_icons.py` | Creates the app icons |

| `static/` | Web page, styles, scripts and PWA files |



\## Limitations



\- There is no login, so this is intended for local use or as a demo.

\- Offline mode can only view previously loaded data.

