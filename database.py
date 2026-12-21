import sqlite3

DATABASE_NAME = "career_analyzer.db"


# DATABASE CONNECTION
def get_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    return conn


# CREATE DATABASE AND TABLES
def create_database():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_skills TEXT,
            job_description TEXT,
            match_percentage REAL,
            user_id INTEGER
        )
    """)

    # Support older databases
    cursor.execute("PRAGMA table_info(analysis_history)")
    columns = [column[1] for column in cursor.fetchall()]

    if "user_id" not in columns:
        cursor.execute("""
            ALTER TABLE analysis_history
            ADD COLUMN user_id INTEGER
        """)

    conn.commit()
    conn.close()


# REGISTER USER
def register_user(name, email, password):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            INSERT INTO users (name, email, password)
            VALUES (?, ?, ?)
        """, (name, email, password))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


# GET USER BY EMAIL
def get_user_by_email(email):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM users WHERE email = ?
    """, (email,))

    user = cursor.fetchone()

    conn.close()

    return user


# SAVE ANALYSIS
def save_analysis(candidate_skills, job_description,
                  percentage, user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO analysis_history
        (candidate_skills, job_description, match_percentage, user_id)
        VALUES (?, ?, ?, ?)
    """, (
        candidate_skills,
        job_description,
        percentage,
        user_id
    ))

    conn.commit()
    conn.close()


# GET ANALYSIS HISTORY
def get_analysis_history(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM analysis_history
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,))

    records = cursor.fetchall()

    conn.close()

    return records


# DELETE ANALYSIS
def delete_analysis(analysis_id, user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM analysis_history
        WHERE id = ? AND user_id = ?
    """, (analysis_id, user_id))

    conn.commit()
    conn.close()


# DASHBOARD STATISTICS
def get_dashboard_stats(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            AVG(match_percentage),
            MAX(match_percentage),
            MIN(match_percentage)
        FROM analysis_history
        WHERE user_id = ?
    """, (user_id,))

    result = cursor.fetchone()

    cursor.execute("""
        SELECT * FROM analysis_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 5
    """, (user_id,))

    recent_analyses = cursor.fetchall()

    conn.close()

    return {
        "total": result[0] or 0,
        "average": round(result[1] or 0, 2),
        "highest": round(result[2] or 0, 2),
        "lowest": round(result[3] or 0, 2),
        "recent": recent_analyses
    }


# UPDATE PASSWORD
def update_password(user_id, new_password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET password = ?
        WHERE id = ?
    """, (new_password, user_id))

    conn.commit()
    conn.close()


# UPDATE USER PROFILE
def update_user_profile(user_id, name, email):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            UPDATE users
            SET name = ?, email = ?
            WHERE id = ?
        """, (name, email, user_id))

        conn.commit()

        return True

    except sqlite3.IntegrityError:

        return False

    finally:
        conn.close()