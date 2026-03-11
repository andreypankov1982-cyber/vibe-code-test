from datetime import datetime

from app.db import get_connection, init_db


def now_str() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def seed_users() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) AS cnt FROM users")
    count = cur.fetchone()["cnt"]

    if count == 0:
        cur.execute(
            "INSERT INTO users (name, role) VALUES (?, ?)",
            ("Диспетчер Анна", "dispatcher"),
        )
        cur.execute(
            "INSERT INTO users (name, role) VALUES (?, ?)",
            ("Мастер Иван", "master"),
        )
        cur.execute(
            "INSERT INTO users (name, role) VALUES (?, ?)",
            ("Мастер Пётр", "master"),
        )
        conn.commit()

    conn.close()


def get_user_id_by_name(name: str) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE name = ?", (name,))
    row = cur.fetchone()
    conn.close()

    if not row:
        raise RuntimeError(f"Пользователь не найден: {name}")

    return row["id"]


def seed_requests() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) AS cnt FROM requests")
    count = cur.fetchone()["cnt"]

    if count == 0:
        master_ivan_id = get_user_id_by_name("Мастер Иван")
        current_time = now_str()

        cur.execute(
            """
            INSERT INTO requests (
                client_name,
                phone,
                address,
                problem_text,
                status,
                assigned_to,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Георгий",
                "89997771122",
                "Глазов, ул. Калинина, д.2, кв. 322",
                "Не работает освещение",
                "new",
                None,
                current_time,
                current_time,
            ),
        )

        cur.execute(
            """
            INSERT INTO requests (
                client_name,
                phone,
                address,
                problem_text,
                status,
                assigned_to,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Галина",
                "89364557896",
                "Глазов, ул. Калинина, д.6, кв. 322",
                "Бежит кран",
                "assigned",
                master_ivan_id,
                current_time,
                current_time,
            ),
        )

        cur.execute(
            """
            INSERT INTO requests (
                client_name,
                phone,
                address,
                problem_text,
                status,
                assigned_to,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Вера",
                "89452113654",
                "Глазов, ул. Калинина, д.1, кв. 322",
                "Капает труба",
                "done",
                master_ivan_id,
                current_time,
                current_time,
            ),
        )

        conn.commit()

    conn.close()


def seed_all() -> None:
    init_db()
    seed_users()
    seed_requests()


if __name__ == "__main__":
    seed_all()