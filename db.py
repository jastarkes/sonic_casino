import sqlite3

DB = "casino.db"


def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS teams (
                chat_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                balance INTEGER DEFAULT 500,
                bet INTEGER,
                last_answer TEXT,
                last_correct INTEGER
            )
        """)


def _row(cur, chat_id):
    cur.execute("SELECT chat_id, name, balance, bet, last_answer, last_correct FROM teams WHERE chat_id=?", (chat_id,))
    row = cur.fetchone()
    if not row:
        return None
    return dict(zip(["chat_id", "name", "balance", "bet", "last_answer", "last_correct"], row))


def get_team(chat_id):
    with sqlite3.connect(DB) as con:
        return _row(con.cursor(), chat_id)


def register_team(chat_id, name):
    with sqlite3.connect(DB) as con:
        con.execute("INSERT OR IGNORE INTO teams (chat_id, name) VALUES (?, ?)", (chat_id, name))


def set_bet(chat_id, amount):
    with sqlite3.connect(DB) as con:
        con.execute("UPDATE teams SET bet=? WHERE chat_id=?", (amount, chat_id))


def update_balance(chat_id, delta, answer_text, result):
    with sqlite3.connect(DB) as con:
        con.execute(
            "UPDATE teams SET balance=balance+?, bet=NULL, last_answer=?, last_correct=? WHERE chat_id=?",
            (delta, answer_text, result, chat_id),
        )


def reset_round_bets():
    with sqlite3.connect(DB) as con:
        con.execute("UPDATE teams SET bet=NULL")


def set_balance(team_name, amount):
    with sqlite3.connect(DB) as con:
        cur = con.execute("UPDATE teams SET balance=? WHERE LOWER(name)=LOWER(?)", (amount, team_name))
        return cur.rowcount > 0


def get_all_teams():
    with sqlite3.connect(DB) as con:
        cur = con.execute("SELECT chat_id, name, balance, bet, last_answer, last_correct FROM teams ORDER BY balance DESC")
        cols = ["chat_id", "name", "balance", "bet", "last_answer", "last_correct"]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
