import sqlite3
import pandas as pd
import streamlit as st

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

st.set_page_config(page_title="CineScope OTT Manager", page_icon="🎬", layout="wide")
st.title("🎬 CineScope – OTT Content Manager")
st.caption("Manage movies and shows using Streamlit, DB-API, SQLite and MySQL.")

SAMPLE = [
    ("Stranger Things", "Netflix", "Show", "Sci-Fi", 2016, "TV-14", None),
    ("The Gray Man", "Netflix", "Movie", "Action", 2022, "PG-13", 122),
    ("The Family Man", "Prime Video", "Show", "Thriller", 2019, "TV-MA", None),
    ("Farzi", "Prime Video", "Show", "Crime", 2023, "TV-MA", None),
    ("Inside Out 2", "Disney+", "Movie", "Animation", 2024, "PG", 96)
]
COLS = ["id", "title", "platform", "content_type", "genre",
        "release_year", "rating", "runtime"]


def connect(db, cfg):
    if db == "SQLite":
        return sqlite3.connect(cfg["path"])
    if not MYSQL_AVAILABLE:
        raise ImportError("Install MySQL connector: pip install mysql-connector-python")
    return mysql.connector.connect(
        host=cfg["host"], user=cfg["user"], password=cfg["password"],
        port=cfg["port"], database=cfg["database"]
    )


def ph(db):
    return "?" if db == "SQLite" else "%s"


def close_db(conn, cur):
    if cur is not None:
        cur.close()
    if conn is not None:
        conn.close()


def initialize(db, cfg):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        if db == "SQLite":
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ott_titles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL, platform TEXT NOT NULL,
                    content_type TEXT NOT NULL, genre TEXT,
                    release_year INTEGER, rating TEXT, runtime INTEGER
                )
            """)
        else:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ott_titles (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(150) NOT NULL, platform VARCHAR(80) NOT NULL,
                    content_type VARCHAR(20) NOT NULL, genre VARCHAR(80),
                    release_year INT, rating VARCHAR(20), runtime INT
                )
            """)
        cur.execute("SELECT COUNT(*) FROM ott_titles")
        if cur.fetchone()[0] == 0:
            p = ph(db)
            cur.executemany(
                f"""INSERT INTO ott_titles
                (title, platform, content_type, genre, release_year, rating, runtime)
                VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})""", SAMPLE
            )
        conn.commit()
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            close_db(conn, cur)


def read_all(db, cfg):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        cur.execute("SELECT * FROM ott_titles ORDER BY id")
        return pd.DataFrame(cur.fetchall(), columns=COLS)
    finally:
        if conn:
            close_db(conn, cur)


def read_filtered(db, cfg, platform, kind, keyword):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        p = ph(db)
        sql = "SELECT * FROM ott_titles WHERE 1=1"
        vals = []
        if platform != "All":
            sql += f" AND platform = {p}"
            vals.append(platform)
        if kind != "All":
            sql += f" AND content_type = {p}"
            vals.append(kind)
        if keyword.strip():
            sql += f" AND title LIKE {p}"
            vals.append("%" + keyword.strip() + "%")
        cur.execute(sql + " ORDER BY id", tuple(vals))
        return pd.DataFrame(cur.fetchall(), columns=COLS)
    finally:
        if conn:
            close_db(conn, cur)


def get_one(db, cfg, rid):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM ott_titles WHERE id = {ph(db)}", (rid,))
        return cur.fetchone()
    finally:
        if conn:
            close_db(conn, cur)


def create_record(db, cfg, values):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        p = ph(db)
        cur.execute(f"""INSERT INTO ott_titles
            (title, platform, content_type, genre, release_year, rating, runtime)
            VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})""", values)
        conn.commit()
        return cur.lastrowid
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            close_db(conn, cur)


def update_record(db, cfg, rid, values):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        p = ph(db)
        cur.execute(f"""UPDATE ott_titles SET title={p}, platform={p},
            content_type={p}, genre={p}, release_year={p}, rating={p},
            runtime={p} WHERE id={p}""", (*values, rid))
        conn.commit()
        return cur.rowcount
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            close_db(conn, cur)


def delete_record(db, cfg, rid):
    conn = cur = None
    try:
        conn = connect(db, cfg)
        cur = conn.cursor()
        cur.execute(f"DELETE FROM ott_titles WHERE id = {ph(db)}", (rid,))
        conn.commit()
        return cur.rowcount
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if conn:
            close_db(conn, cur)


# Sidebar: select database and page
st.sidebar.header("CineScope")
db = st.sidebar.selectbox("Choose Database", ["SQLite", "MySQL"])
cfg = {}
if db == "SQLite":
    cfg["path"] = st.sidebar.text_input("Database file", "cinescope.db")
else:
    st.sidebar.subheader("MySQL Settings")
    cfg["host"] = st.sidebar.text_input("Host", "localhost")
    cfg["user"] = st.sidebar.text_input("Username", "root")
    cfg["password"] = st.sidebar.text_input("Password", type="password")
    cfg["port"] = st.sidebar.number_input("Port", 1, 65535, 3306)
    cfg["database"] = st.sidebar.text_input("Database", "cinescope_db")

page = st.sidebar.radio("Navigation", ["Dashboard", "Create", "Read", "Update", "Delete"])

try:
    initialize(db, cfg)
    st.sidebar.success(f"{db} connected")
except Exception as e:
    st.error(f"Database connection failed: {e}")
    if db == "MySQL" and not MYSQL_AVAILABLE:
        st.info("Run: pip install mysql-connector-python")
    st.stop()

# Dashboard
if page == "Dashboard":
    st.subheader("Dashboard Overview")
    try:
        df = read_all(db, cfg)
        a, b, c, d = st.columns(4)
        a.metric("Total Titles", len(df))
        b.metric("Movies", int((df.content_type == "Movie").sum()))
        c.metric("Shows", int((df.content_type == "Show").sum()))
        d.metric("Platforms", int(df.platform.nunique()))
        st.subheader("OTT Library")
        st.dataframe(df, use_container_width=True, hide_index=True)
        if not df.empty:
            x, y = st.columns(2)
            with x:
                st.caption("Content by Type")
                st.bar_chart(df.content_type.value_counts())
            with y:
                st.caption("Titles by Platform")
                st.bar_chart(df.platform.value_counts())
    except Exception as e:
        st.error(f"Could not load records: {e}")

# Create
elif page == "Create":
    st.subheader("➕ Create – Add a New Title")
    with st.form("create_form", clear_on_submit=True):
        title = st.text_input("Title *")
        x, y = st.columns(2)
        with x:
            platform = st.selectbox("Platform", [
                "Netflix", "Prime Video", "Disney+", "JioCinema",
                "SonyLIV", "ZEE5", "Other"
            ])
            kind = st.selectbox("Content Type", ["Movie", "Show"])
            genre = st.text_input("Genre *")
        with y:
            year = st.number_input("Release Year", 1900, 2100, 2024)
            rating = st.selectbox("Rating", [
                "U", "U/A 7+", "U/A 13+", "U/A 16+", "A",
                "G", "PG", "PG-13", "R", "TV-Y", "TV-Y7",
                "TV-PG", "TV-14", "TV-MA", "Not Rated"
            ])
        has_runtime = st.checkbox("Runtime is available", value=True)
        runtime = st.number_input("Runtime (minutes)", 1, 1000, 100) if has_runtime else None
        submit = st.form_submit_button("Add Title", type="primary")
    if submit:
        if not title.strip() or not genre.strip():
            st.error("Title and genre are required.")
        else:
            try:
                rid = create_record(db, cfg, (
                    title.strip(), platform, kind, genre.strip(),
                    int(year), rating, int(runtime) if runtime is not None else None
                ))
                st.success(f"Record inserted successfully. New ID: {rid}")
            except Exception as e:
                st.error(f"Insert failed: {e}")

# Read
elif page == "Read":
    st.subheader("📚 Read – View and Search Titles")
    try:
        df = read_all(db, cfg)
        if df.empty:
            st.info("No records found. Add a title from the Create page.")
        else:
            x, y, z = st.columns(3)
            platforms = ["All"] + sorted(df.platform.dropna().unique().tolist())
            selected_platform = x.selectbox("Platform", platforms)
            selected_kind = y.selectbox("Content Type", ["All", "Movie", "Show"])
            keyword = z.text_input("Search title")
            result = read_filtered(db, cfg, selected_platform, selected_kind, keyword)
            st.caption(f"Records found: {len(result)}")
            if result.empty:
                st.warning("No records match these filters.")
            else:
                st.dataframe(result, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Read failed: {e}")

# Update
elif page == "Update":
    st.subheader("✏️ Update – Edit an Existing Title")
    try:
        df = read_all(db, cfg)
        if df.empty:
            st.info("No records available to update.")
        else:
            options = {
                int(r.id): f"{int(r.id)} – {r.title} ({r.platform})"
                for r in df.itertuples()
            }
            rid = st.selectbox("Choose record", list(options), format_func=lambda v: options[v])
            old = get_one(db, cfg, rid)
            if old:
                with st.form("update_form"):
                    st.caption(f"Editing record ID: {rid}")
                    x, y = st.columns(2)
                    title = x.text_input("Title", old[1])
                    platform = x.text_input("Platform", old[2])
                    kind = x.selectbox("Content Type", ["Movie", "Show"],
                                       index=0 if old[3] == "Movie" else 1)
                    genre = x.text_input("Genre", old[4] or "")
                    year = y.number_input("Release Year", 1900, 2100,
                                           int(old[5]) if old[5] else 2024)
                    ratings = ["U", "U/A 7+", "U/A 13+", "U/A 16+", "A",
                               "G", "PG", "PG-13", "R", "TV-Y", "TV-Y7",
                               "TV-PG", "TV-14", "TV-MA", "Not Rated"]
                    current_rating = old[6] if old[6] in ratings else "Not Rated"
                    rating = y.selectbox("Rating", ratings,
                                          index=ratings.index(current_rating))
                    has_runtime = st.checkbox("Runtime is available", old[7] is not None)
                    runtime = st.number_input("Runtime (minutes)", 1, 1000,
                                               int(old[7]) if old[7] else 100) if has_runtime else None
                    submit = st.form_submit_button("Save Changes", type="primary")
                if submit:
                    if not title.strip() or not platform.strip() or not genre.strip():
                        st.error("Title, platform and genre cannot be empty.")
                    else:
                        try:
                            changed = update_record(db, cfg, rid, (
                                title.strip(), platform.strip(), kind, genre.strip(),
                                int(year), rating, int(runtime) if runtime is not None else None
                            ))
                            st.success("Record updated successfully." if changed else "No changes made.")
                        except Exception as e:
                            st.error(f"Update failed: {e}")
    except Exception as e:
        st.error(f"Could not load record: {e}")

# Delete
elif page == "Delete":
    st.subheader("🗑️ Delete – Remove a Title")
    st.warning("Deleting a record is permanent. Confirm the selected record before deleting.")
    try:
        df = read_all(db, cfg)
        if df.empty:
            st.info("No records available to delete.")
        else:
            options = {
                int(r.id): f"{int(r.id)} – {r.title} ({r.platform})"
                for r in df.itertuples()
            }
            rid = st.selectbox("Choose record to delete", list(options),
                               format_func=lambda v: options[v])
            selected = get_one(db, cfg, rid)
            if selected:
                st.dataframe(pd.DataFrame([selected], columns=COLS),
                             use_container_width=True, hide_index=True)
                confirm = st.checkbox("I confirm that I want to delete this record.")
                if st.button("Delete Record", type="primary", disabled=not confirm):
                    try:
                        count = delete_record(db, cfg, rid)
                        if count:
                            st.success("Record deleted successfully.")
                            st.rerun()
                        else:
                            st.error("Record was not found.")
                    except Exception as e:
                        st.error(f"Delete failed: {e}")
    except Exception as e:
        st.error(f"Could not load records: {e}")

st.divider()
st.caption("CineScope | Python • Streamlit • DB-API • SQLite • MySQL")
