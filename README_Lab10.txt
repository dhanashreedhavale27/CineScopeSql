# CineScope – Lab 10

Streamlit CRUD application for the CineScope OTT domain.

## Install
```bash
pip install -r requirements.txt
```

## SQLite
Place your Lab 9 `cinescope.db` file in the same folder as `app.py`.
If the database/table is missing, the application creates it and inserts the five Lab 9 sample records only when the table is empty.

## MySQL
Start MySQL Server. The application uses the existing `cinescope_db` database and `ott_titles` table from Lab 9. Select MySQL in the sidebar and enter your own connection details. The password is entered in the app and is not stored in `app.py`.

## Run
```bash
streamlit run app.py
```
The browser usually opens at `http://localhost:8501`.

## Features
- Select SQLite or MySQL
- Dashboard with title, movie, show and platform counts
- Create records using a Streamlit form
- Read all records, filter by platform/content type and search by title
- Update an existing record selected by ID
- Delete a record selected by ID with a confirmation checkbox

All CRUD operations use parameterized SQL. Insert, update and delete use commit/rollback handling. Cursors and connections are closed after each database operation.
