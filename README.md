# SQL and ETL Assistant

This project is a beginner-friendly, chat-based data assistant. You ask it a question in everyday language, and it chooses one of two tasks:

- **SQL:** ask questions about data stored in PostgreSQL.
- **ETL:** extract data from an API, or transform data in a file.

The assistant uses a Google Gemini model to understand your request and perform the task.

## What you need

- Python 3
- A Google Gemini API key
- PostgreSQL, if you want to use the SQL features
- An internet connection when using the assistant or extracting data from an API

## 1. Set up Python

Open a terminal in the project folder and create a virtual environment:

```powershell
python -m venv env
```

Activate it in PowerShell:

```powershell
.\env\Scripts\Activate.ps1
```

Install the packages used by the application:

```powershell
python -m pip install langchain langchain-core langgraph langchain-google-genai python-dotenv pandas requests psycopg2-binary ipython
```

If you plan to read or write Parquet files, also install:

```powershell
python -m pip install pyarrow
```

## 2. Add your API key

Create a file named `.env` in the project folder and add your Gemini API key:

```text
GEMINI_API_KEY=your_gemini_api_key
```

The `.env` file is ignored by Git. Do not share it or commit it to the repository.

## 3. Set up PostgreSQL (for SQL questions)

Start PostgreSQL and create an empty database. Then add its connection details to `.env`:

```text
host=localhost
port=5432
database=your_database_name
user=your_postgres_username
password=your_postgres_password
```

The project includes example CSV files in `data/`. To create the tables and load those files, run:

```powershell
python feed_db.py
```

> **Warning:** Running `feed_db.py` clears the existing rows in its tables before loading the CSV files again. Back up any data you want to keep.

## 4. Run the assistant

Run the application from the project folder:

```powershell
python main.py
```

The example request is written in `main.py`. To try another request, replace the example text in that file and run the command again.

### Example requests

**Ask about database data:**

```text
Which payment methods are used most often?
```

SQL questions need PostgreSQL to be configured and loaded as described above.

**Extract data from an API:**

```text
Extract data from https://pokeapi.co/api/v2/pokemon and save it as a CSV in data/extract.
```

The extraction tool currently expects the API response to contain a `results` list. Supported output formats are CSV, JSON, and Parquet.

**Transform a file:**

```text
Filter data/extract/extracted_data.csv to show only Bulbasaur and save the result in data/transform as CSV.
```

> **Safety note:** The ETL transformation feature asks the language model to generate Python code and then executes that code. Use it only with data and requests you trust.

## Project layout

```text
agents/
  data_agent.py       Chooses the SQL or ETL assistant
  sql_analyst.py      Answers questions using PostgreSQL
  ETL_analyst.py      Handles API extraction and file transformations
models/
  schema.py           Defines the data passed between the agents
utils/
  database.py         Reads database schema and runs SQL queries
  etl_tools.py        Reads, extracts, and transforms data
  llm_pick.py         Configures the language model
data/                 Example CSV files and generated output
feed_db.py            Creates database tables and loads example CSV files
main.py               Starts the assistant with an example request
```

## Troubleshooting

- **Missing API key:** Check that `.env` exists in the project folder and contains `GEMINI_API_KEY`.
- **Database connection error:** Confirm PostgreSQL is running and that the host, port, database, username, and password in `.env` are correct.
- **Missing CSV file:** Run `feed_db.py` only after checking that the required example CSV files are in `data/`.
- **Package not found:** Activate the virtual environment and repeat the package installation command.
