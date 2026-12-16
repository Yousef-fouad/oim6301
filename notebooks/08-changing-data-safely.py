# /// script
# requires-python = ">=3.12,<3.15"
# dependencies = [
#     "marimo[sql]",
#     "duckdb",
#     "polars",
#     "pyarrow",
#     "requests",
# ]
# ///
"""Changing data safely.
"""

import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium", sql_output="polars")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _():
    import duckdb
    import requests

    return duckdb, requests


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Changing Data Safely

    In this notebook we change the data in a database and look at what keeps a change from going wrong. We start with a delete the database refuses, then make a change that takes several statements, and end with a value typed by a user, which has to go into a query. We use the towns and counties again, with their keys declared.

    | | |
    |---|---|
    | ✏️ | Your turn. Add cells with the **+** button |

    For a written answer, add a cell under the question, open the cell's **⋯** menu and choose **Convert to Markdown**.

    The ✏️ exercises are for practice. They are not part of a checkpoint. The **Going further** at the end of an exercise is optional; try it once the rest is done.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Work with your agent the same way as in notebook 7. Try it yourself first, or write the steps in words. Then ask your agent, ask it to explain any line you could not have written, and ask which concepts its answer used. Do exercise A by hand.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **The data.** This notebook uses `combining-towns.duckdb`, the towns database notebook 7 downloaded into your `data` folder. The next cell downloads it if it is not there.
    """)
    return


@app.cell
def _(mo, requests):
    _folder = mo.notebook_dir().parent / "data"
    _folder.mkdir(exist_ok=True)
    towns_database = _folder / "combining-towns.duckdb"
    if not towns_database.exists():
        _reply = requests.get(
            f"https://oim7510.github.io/data/combining/{towns_database.name}", timeout=60
        )
        _reply.raise_for_status()
        towns_database.write_bytes(_reply.content)
    towns_database.name
    return (towns_database,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **A fresh copy for every cell.** Each cell in this notebook changes the data, so each one starts from a copy of its own. `build_database()` makes a new database in memory, creates the two tables with their keys, as notebook 6 did, and loads the rows from the file into them. The file in your `data` folder does not change.
    """)
    return


@app.cell
def _(duckdb, towns_database):
    def build_database():
        with duckdb.connect(towns_database, read_only=True) as source:
            county_rows = source.sql("SELECT name, towns, population FROM counties").fetchall()
            town_rows = source.sql("""
                SELECT name, county, population,
                       income_per_capita_dollars, average_single_family_bill_dollars
                FROM towns
            """).fetchall()
        database = duckdb.connect()
        database.execute("""
            CREATE TABLE counties (
                name       VARCHAR PRIMARY KEY,
                towns      INTEGER NOT NULL CHECK (towns >= 0),
                population INTEGER NOT NULL CHECK (population > 0)
            )
        """)
        database.execute("""
            CREATE TABLE towns (
                name                               VARCHAR PRIMARY KEY,
                county                             VARCHAR NOT NULL REFERENCES counties(name),
                population                         INTEGER NOT NULL CHECK (population > 0),
                income_per_capita_dollars          INTEGER,
                average_single_family_bill_dollars INTEGER CHECK (average_single_family_bill_dollars >= 0)
            )
        """)
        database.executemany("INSERT INTO counties VALUES (?, ?, ?)", county_rows)
        database.executemany("INSERT INTO towns VALUES (?, ?, ?, ?, ?)", town_rows)
        return database

    return (build_database,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The following cell builds one copy and counts the rows of both tables.
    """)
    return


@app.cell
def _(build_database):
    build_database().sql("""
        SELECT (SELECT count(*) FROM towns) AS towns,
               (SELECT count(*) FROM counties) AS counties
    """).pl()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    There are 351 towns in 14 counties.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 1. Deleting a Row Others Point At

    `towns.county` is a foreign key to `counties.name`, so every county that has towns is a row other rows point at. The following cell tries to delete Suffolk County, which has four towns. As in notebook 6, `try` and `except` catch the refusal, and the cell shows the message.
    """)
    return


@app.cell
def _(build_database, duckdb):
    _database = build_database()
    try:
        _database.execute("DELETE FROM counties WHERE name = 'Suffolk'")
        _message = "deleted"
    except duckdb.ConstraintException as _error:
        _message = str(_error).splitlines()[0]
    _message
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    DuckDB refuses the delete. Suffolk stays, and its four towns keep their county; none of them gets `NULL`. The message says the key is still referenced.

    In SQL Server and PostgreSQL, a foreign key can be declared with `ON DELETE CASCADE`, and then deleting a county deletes its towns too. DuckDB refuses that declaration, so here the delete is always refused. To delete a county, we delete its towns first. The following cell does that and counts the rows again.
    """)
    return


@app.cell
def _(build_database):
    _database = build_database()
    _database.execute("DELETE FROM towns WHERE county = 'Suffolk'")
    _database.execute("DELETE FROM counties WHERE name = 'Suffolk'")
    _database.sql("""
        SELECT (SELECT count(*) FROM towns) AS towns,
               (SELECT count(*) FROM counties) AS counties
    """).pl()
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Now there are 347 towns and 13 counties. Once the four towns are gone, no row points at Suffolk, and the delete runs.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## ✏️ A · A County and Its Towns

    **No agent for this one,** and no code completion either. When the editor suggests code in grey as you type, press Esc and keep typing your own.

    1. In a cell of your own, start from `build_database()` and try to delete Norfolk County. Show the message. *Check yourself: the message contains `still referenced`.*
    2. Delete Norfolk the way that works, then count the rows of both tables. *Check yourself: 323 towns and 13 counties.*
    3. In another cell, start from a fresh copy and try to move Wellesley into a county that does not exist, with `UPDATE towns SET county = 'Atlantis' WHERE name = 'Wellesley'`. *Check yourself: the message contains `does not exist`.*
    4. In a markdown cell under it, explain what would happen to Wellesley in step 3 if `towns` had no foreign key.

    **Going further.** Pick a table in your database project that other tables point at. Which delete from it would a manager of that business ask for, and what should happen to the rows that point at it?
    """)
    return


@app.cell
def _(build_database, duckdb):
    _database = build_database()
    try:
        _database.execute("DELETE FROM counties WHERE name = 'Norfolk'")
        _message = "deleted"
    except duckdb.ConstraintException as _error:
        _message = str(_error).splitlines()[0]
    _message
    return


@app.cell
def _(build_database):
    _database = build_database()
    _database.execute("DELETE FROM towns WHERE county = 'Norfolk'")
    _database.execute("DELETE FROM counties WHERE name = 'Norfolk'")
    _database.sql("""
        SELECT (SELECT count(*) FROM towns) AS towns,
               (SELECT count(*) FROM counties) AS counties
    """).pl()
    return


@app.cell
def _(build_database, duckdb):
    _database = build_database()
    try:
        _database.execute("UPDATE towns SET county = 'Atlantis' WHERE name = 'Wellesley'")
        _message = "updated"
    except duckdb.ConstraintException as _error:
        _message = str(_error).splitlines()[0]
    _message
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Without the foreign key, the update would succeed. Wellesley's county would
    become Atlantis, even though Atlantis does not exist in `counties`, leaving
    a town that refers to a nonexistent county.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Exercise A · Going further — Investment Club database**

    A manager might ask to remove a portfolio that has been closed. In my
    Investment Club database, `trades` rows refer to a portfolio through
    `portfolio_id`, so the database should **refuse to delete a portfolio while
    transactions still refer to it**. Those trades document the portfolio's
    history and should not disappear silently. The manager should preserve the
    trade history (for example, by marking the portfolio closed) or use an
    explicitly approved archival process before deleting anything. This is the
    same referential-integrity principle that protects the counties and towns.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 2. Changes That Belong Together

    `counties` keeps a count of its towns in the `towns` column. That count is a fact stored twice, once as a number and once as the rows of `towns`, so a change to one has to change the other. Moving Brookline from Norfolk County to Suffolk County takes three statements: change Brookline's county, take one from Norfolk's count, and add one to Suffolk's.

    The following function lists every county whose stored count differs from the number of its towns in `towns`. When the data agrees with itself, the result is empty.
    """)
    return


@app.function
def find_wrong_counts(database):
    return database.sql("""
        SELECT c.name, c.towns AS stored_count, count(t.name) AS counted_towns
        FROM counties AS c
        LEFT JOIN towns AS t ON t.county = c.name
        GROUP BY c.name, c.towns
        HAVING c.towns <> count(t.name)
    """).pl()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The next cell runs the three statements one after another. The third has a typo, `town` for `towns`, so it fails. The cell shows the error and then the counts that disagree.
    """)
    return


@app.cell
def _(build_database, duckdb, mo):
    _database = build_database()
    try:
        _database.execute("UPDATE towns SET county = 'Suffolk' WHERE name = 'Brookline'")
        _database.execute("UPDATE counties SET towns = towns - 1 WHERE name = 'Norfolk'")
        _database.execute("UPDATE counties SET town = towns + 1 WHERE name = 'Suffolk'")
        _message = "no error"
    except duckdb.Error as _error:
        _message = str(_error).splitlines()[0]
    mo.vstack([_message, find_wrong_counts(_database)])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The first two statements were kept and the third was not. Brookline is now in Suffolk and Norfolk's count went down, but Suffolk's count is still 4 while it has five towns. Each row on its own is valid, so no constraint refuses anything, and the database now holds half a change.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **A transaction** groups statements so that either all of them are kept or none is. This property is called **atomicity**. In Python, `begin()` starts the transaction, `commit()` keeps its changes, and `rollback()` undoes every change since `begin()`. With `try` and `except` around them, an error in any statement leads to `rollback()`. The next cell runs the same three statements, typo included, as one transaction.
    """)
    return


@app.cell
def _(build_database, duckdb, mo):
    _database = build_database()
    try:
        _database.begin()
        _database.execute("UPDATE towns SET county = 'Suffolk' WHERE name = 'Brookline'")
        _database.execute("UPDATE counties SET towns = towns - 1 WHERE name = 'Norfolk'")
        _database.execute("UPDATE counties SET town = towns + 1 WHERE name = 'Suffolk'")
        _database.commit()
        _message = "committed"
    except duckdb.Error as _error:
        _database.rollback()
        _message = "rolled back: " + str(_error).splitlines()[0]
    mo.vstack([
        _message,
        find_wrong_counts(_database),
        _database.sql("SELECT name, county FROM towns WHERE name = 'Brookline'").pl(),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This time nothing changed. No count is wrong, and Brookline is still in Norfolk.

    The next cell runs the same transaction with the typo fixed.
    """)
    return


@app.cell
def _(build_database, duckdb, mo):
    _database = build_database()
    try:
        _database.begin()
        _database.execute("UPDATE towns SET county = 'Suffolk' WHERE name = 'Brookline'")
        _database.execute("UPDATE counties SET towns = towns - 1 WHERE name = 'Norfolk'")
        _database.execute("UPDATE counties SET towns = towns + 1 WHERE name = 'Suffolk'")
        _database.commit()
        _message = "committed"
    except duckdb.Error as _error:
        _database.rollback()
        _message = "rolled back: " + str(_error).splitlines()[0]
    mo.vstack([
        _message,
        find_wrong_counts(_database),
        _database.sql("SELECT name, county FROM towns WHERE name = 'Brookline'").pl(),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The message is `committed`, and Brookline is in Suffolk. The list of wrong counts is still empty, because the transaction kept every change.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## ✏️ B · Moving Cambridge

    1. In a cell of your own, start from a fresh copy and move Cambridge from Middlesex County to Suffolk County in one transaction. Then show `find_wrong_counts()` and the two counties' counts. *Check yourself: no wrong counts; Middlesex has 53 towns and Suffolk 5.*
    2. In another cell, run the same transaction with a fourth statement that sets Cambridge's population to 0, which the `CHECK` on `population` refuses. Show that none of the four changes was kept. *Check yourself: Cambridge is in Middlesex, Middlesex has 54 towns and Suffolk 4.*
    3. In a markdown cell under it, name a change in your database project's business that takes more than one statement, and the statements it takes.

    **Going further.** Write a function `move_town(database, town_name, county_name)` that moves any town in one transaction, and test it on a county that does not exist.
    """)
    return


@app.cell
def _(build_database, duckdb, mo):
    _database = build_database()
    try:
        _database.begin()
        _database.execute("UPDATE towns SET county = 'Suffolk' WHERE name = 'Cambridge'")
        _database.execute("UPDATE counties SET towns = towns - 1 WHERE name = 'Middlesex'")
        _database.execute("UPDATE counties SET towns = towns + 1 WHERE name = 'Suffolk'")
        _database.commit()
        _message = "PASS — transaction committed"
    except duckdb.Error as _error:
        _database.rollback()
        _message = "ERROR — " + str(_error).splitlines()[0]
    _county_counts = _database.sql("""
        SELECT name, towns FROM counties
        WHERE name IN ('Middlesex', 'Suffolk') ORDER BY name
    """).pl()
    _cambridge = _database.sql("SELECT name, county FROM towns WHERE name = 'Cambridge'").pl()
    _wrong = find_wrong_counts(_database)
    mo.vstack([
        mo.md("**B1 · Move Cambridge successfully**"),
        mo.md(_message),
        mo.md("**County counts (expected: Middlesex 53, Suffolk 5)**"),
        _county_counts,
        mo.md("**Cambridge's new county**"),
        _cambridge,
        mo.md("**Wrong counts (expected: empty)**"),
        _wrong,
    ])
    return


@app.cell
def _(build_database, duckdb, mo):
    _database = build_database()
    try:
        _database.begin()
        _database.execute("UPDATE towns SET county = 'Suffolk' WHERE name = 'Cambridge'")
        _database.execute("UPDATE counties SET towns = towns - 1 WHERE name = 'Middlesex'")
        _database.execute("UPDATE counties SET towns = towns + 1 WHERE name = 'Suffolk'")
        _database.execute("UPDATE towns SET population = 0 WHERE name = 'Cambridge'")
        _database.commit()
        _message = "Unexpected: transaction committed"
    except duckdb.Error as _error:
        _database.rollback()
        _message = "PASS — rolled back: " + str(_error).splitlines()[0]
    _county_counts = _database.sql("""
        SELECT name, towns FROM counties
        WHERE name IN ('Middlesex', 'Suffolk') ORDER BY name
    """).pl()
    _cambridge = _database.sql("""
        SELECT name, county, population FROM towns WHERE name = 'Cambridge'
    """).pl()
    _wrong = find_wrong_counts(_database)
    mo.vstack([
        mo.md("**B2 · Rejected population and automatic rollback**"),
        mo.md(_message),
        mo.md("**Original counts restored (Middlesex 54, Suffolk 4)**"),
        _county_counts,
        mo.md("**Cambridge remains in Middlesex with its original population**"),
        _cambridge,
        mo.md("**Wrong counts (expected: empty)**"),
        _wrong,
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **B3 · A multi-statement business change in my Investment Club database**

    If a stock changes its ticker symbol, the club must **end the existing row
    in `ticker_history`** by setting its `end_date`, then **insert a new
    `ticker_history` row** with the new ticker and its start date. Both changes
    belong in one transaction: if the insertion fails, the end-date change
    must roll back, so we do not leave the asset without a current ticker.
    """)
    return


@app.cell
def _(duckdb):
    def move_town(database, town_name, county_name):
        try:
            database.begin()
            _town = database.execute(
                "SELECT county FROM towns WHERE name = ?", [town_name]
            ).fetchone()
            if _town is None:
                raise ValueError("Town does not exist: " + town_name)
            _old_county = _town[0]
            _target = database.execute(
                "SELECT name FROM counties WHERE name = ?", [county_name]
            ).fetchone()
            if _target is None:
                raise ValueError("County does not exist: " + county_name)
            if _old_county == county_name:
                database.commit()
                return "No change: town is already in " + county_name
            database.execute(
                "UPDATE towns SET county = ? WHERE name = ?",
                [county_name, town_name],
            )
            database.execute(
                "UPDATE counties SET towns = towns - 1 WHERE name = ?",
                [_old_county],
            )
            database.execute(
                "UPDATE counties SET towns = towns + 1 WHERE name = ?",
                [county_name],
            )
            database.commit()
            return "Moved " + town_name + " from " + _old_county + " to " + county_name
        except (duckdb.Error, ValueError) as _error:
            database.rollback()
            return "Rolled back: " + str(_error).splitlines()[0]

    return (move_town,)


@app.cell
def _(build_database, mo, move_town):
    _database = build_database()
    _invalid_result = move_town(_database, "Cambridge", "Atlantis")
    _after_invalid = _database.sql("""
        SELECT name, county FROM towns WHERE name = 'Cambridge'
    """).pl()
    _valid_result = move_town(_database, "Cambridge", "Suffolk")
    _after_valid = _database.sql("""
        SELECT name, towns FROM counties
        WHERE name IN ('Middlesex', 'Suffolk') ORDER BY name
    """).pl()
    mo.vstack([
        mo.md("**B · Going further — `move_town()` transaction tests**"),
        mo.md("**Invalid target:** " + _invalid_result),
        mo.md("**Cambridge remains unchanged after the failed move:**"),
        _after_invalid,
        mo.md("**Valid target:** " + _valid_result),
        mo.md("**Updated counts after the valid move:**"),
        _after_valid,
        mo.md("**Count discrepancies (expected: empty):**"),
        find_wrong_counts(_database),
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 3. A Value Typed by a User

    A product takes input from the person using it, such as a name typed into a search box or a county picked from a list, and that value goes into a query. The following function finds a town by the name a user typed. It puts the name into the query with an f-string.
    """)
    return


@app.function
def find_town_with_fstring(database, town_name):
    return database.sql(
        f"SELECT name, county, population FROM towns WHERE name = '{town_name}'"
    ).pl()


@app.cell
def _(build_database):
    find_town_with_fstring(build_database(), "Wellesley")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    With `Wellesley`, it finds one town. Now suppose the user types `x' OR '1'='1` into the box:
    """)
    return


@app.cell
def _(build_database):
    find_town_with_fstring(build_database(), "x' OR '1'='1")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    It returns all 351 towns. The quote after `x` closes the string in the query early, so the query became `WHERE name = 'x' OR '1'='1'`, and `'1'='1'` is true for every row. Typing SQL into an input so that it changes the query is called **SQL injection**. Here it reads more rows than it should. On a login form it can skip the password check, and with `x'; DROP TABLE towns; --` it deletes the table.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Write `?` where the value goes.** The value travels beside the query as a **parameter**, and the database never reads it as SQL. A query written this way is called a **parameterized query**. In DuckDB, `.sql()` takes the values in `params`, one for each `?`, in order.
    """)
    return


@app.function
def find_town(database, town_name):
    return database.sql(
        "SELECT name, county, population FROM towns WHERE name = ?",
        params=[town_name],
    ).pl()


@app.cell
def _(build_database):
    find_town(build_database(), "x' OR '1'='1")
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The result is empty, because no town is named `x' OR '1'='1`. With `Wellesley`, the same function finds Wellesley.

    Any value that comes from outside your code goes into a query as a parameter. The mark depends on the library: `?` in DuckDB and SQLite, `%s` in pymssql.

    Full reference: [SQL handbook, §27, Running SQL from a notebook](https://oim6301.github.io/handbooks/sql/04-building-and-loading/#27-running-sql-from-a-notebook)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## ✏️ C · Towns in a County

    1. Write a function `find_towns_in(database, county_name)` that returns the towns of one county with their average single-family tax bill, the highest bill first, with `?` for the county. *Check yourself: Norfolk has 28 towns, and Brookline is first, 26,237.*
    2. Call it with `Norfolk' OR '1'='1`. *Check yourself: no rows.*
    3. Ask your agent for the same function, without mentioning `?`. In a markdown cell under its answer, explain whether its query is safe from SQL injection and how you can tell from the code.

    **Going further.** Put a dropdown of the counties above your function with `mo.ui.dropdown`, so that a user picks a county and sees its towns.
    """)
    return


@app.function
def find_towns_in(database, county_name):
    return database.sql("""
        SELECT name, county, average_single_family_bill_dollars
        FROM towns
        WHERE county = ?
        ORDER BY average_single_family_bill_dollars DESC NULLS LAST, name
    """, params=[county_name]).pl()


@app.cell
def _(build_database, mo):
    _database = build_database()
    _norfolk = find_towns_in(_database, "Norfolk")
    _injection = find_towns_in(_database, "Norfolk' OR '1'='1")
    mo.vstack([
        mo.md("**C1 · Norfolk's towns, ordered by highest tax bill**"),
        mo.md("Expected: **28 towns**; Brookline first, bill **$26,237**."),
        mo.md("Returned rows: **" + str(_norfolk.height) + "**"),
        _norfolk,
        mo.md("**C2 · Injection attempt using the same safe function**"),
        mo.md("Returned rows: **" + str(_injection.height) + "** (expected: 0)"),
        _injection,
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **C3 · Review of the agent-generated function**

    The function `find_towns_in(database, county_name)` shown above is **safe
    from SQL injection** because it uses `WHERE county = ?` and passes the
    typed county as `params=[county_name]`. The user input is treated only as
    a value; it cannot change the SQL statement. An unsafe answer would use
    an f-string to insert the typed name directly into `WHERE county = '...'`.
    The test with `Norfolk' OR '1'='1` returns **zero rows**, confirming that
    the injected text cannot change the filter into an always-true condition.
    """)
    return


@app.cell
def _(build_database, mo):
    _database = build_database()
    _counties = [
        _row[0] for _row in _database.execute(
            "SELECT name FROM counties ORDER BY name"
        ).fetchall()
    ]
    county_dropdown = mo.ui.dropdown(
        options=_counties,
        value="Norfolk",
        label="Choose a county",
    )
    mo.vstack([
        mo.md("**C · Going further — Interactive county search**"),
        mo.md("Select a county below to update the results automatically."),
        county_dropdown,
    ])
    return (county_dropdown,)


@app.cell
def _(build_database, county_dropdown, mo):
    _database = build_database()
    _result = find_towns_in(_database, county_dropdown.value)
    mo.vstack([
        mo.md("### Towns in " + county_dropdown.value),
        mo.md("**Number of towns:** " + str(_result.height)),
        _result,
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    **Self-check:**

    - [x] I can explain why a database refuses to delete a row that other rows point at, and delete it in an order that works
    - [x] I can put statements that belong together in one transaction, and say what happens when one of them fails
    - [x] I can put a value a user typed into a query with `?`, and explain what an f-string would let that user do
    """)
    return


if __name__ == "__main__":
    app.run()
