from datetime import datetime

from app.db import get_connection


def now_str() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def get_all_users() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, role FROM users ORDER BY id")
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows


def get_masters() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, role FROM users WHERE role = 'master' ORDER BY id"
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows


def create_request(
    client_name: str,
    phone: str,
    address: str,
    problem_text: str,
) -> int:
    conn = get_connection()
    cur = conn.cursor()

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
            client_name,
            phone,
            address,
            problem_text,
            "new",
            None,
            current_time,
            current_time,
        ),
    )

    request_id = cur.lastrowid
    conn.commit()
    conn.close()
    return request_id


def get_all_requests(status: str | None = None) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()

    query = """
        SELECT
            r.id,
            r.client_name,
            r.phone,
            r.address,
            r.problem_text,
            r.status,
            r.assigned_to,
            r.created_at,
            r.updated_at,
            u.name AS master_name
        FROM requests r
        LEFT JOIN users u ON u.id = r.assigned_to
    """
    params = []

    if status:
        query += " WHERE r.status = ?"
        params.append(status)

    query += " ORDER BY r.id DESC"

    cur.execute(query, params)
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows

def get_user_by_id(user_id: int) -> dict | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, role FROM users WHERE id = ?",
        (user_id,),
    )
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def get_requests_for_master(master_id: int) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            id,
            client_name,
            phone,
            address,
            problem_text,
            status,
            assigned_to,
            created_at,
            updated_at
        FROM requests
        WHERE assigned_to = ?
        ORDER BY id DESC
        """,
        (master_id,),
    )
    rows = [dict(row) for row in cur.fetchall()]
    conn.close()
    return rows

def assign_request_to_master(request_id: int, master_id: int) -> bool:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE requests
        SET assigned_to = ?,
            status = 'assigned',
            updated_at = ?
        WHERE id = ?
          AND status = 'new'
        """,
        (master_id, now_str(), request_id),
    )

    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated

def update_request_status(request_id: int, new_status: str) -> bool:
    conn = get_connection()
    cur = conn.cursor()

    if new_status == "canceled":
        cur.execute(
            """
            UPDATE requests
            SET status = ?,
                updated_at = ?
            WHERE id = ?
              AND status IN ('new', 'assigned')
            """,
            (new_status, now_str(), request_id),
        )
    else:
        cur.execute(
            """
            UPDATE requests
            SET status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (new_status, now_str(), request_id),
        )

    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated

def take_request_in_progress(request_id: int, master_id: int) -> bool:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE requests
        SET status = 'in_progress',
            updated_at = ?
        WHERE id = ?
          AND assigned_to = ?
          AND status = 'assigned'
        """,
        (now_str(), request_id, master_id),
    )

    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated


def complete_request(request_id: int, master_id: int) -> bool:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        UPDATE requests
        SET status = 'done',
            updated_at = ?
        WHERE id = ?
          AND assigned_to = ?
          AND status = 'in_progress'
        """,
        (now_str(), request_id, master_id),
    )

    updated = cur.rowcount > 0
    conn.commit()
    conn.close()
    return updated