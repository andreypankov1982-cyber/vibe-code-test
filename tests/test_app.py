from datetime import datetime

import pytest
from fastapi.testclient import TestClient

import app.db as db_module
from app.db import get_connection, init_db
from app.main import app
from app.seed import seed_users


@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db_path = tmp_path / "test_repair_service.db"
    monkeypatch.setattr(db_module, "DB_PATH", test_db_path)

    init_db()
    seed_users()

    with TestClient(app) as test_client:
        yield test_client


def test_create_request_has_new_status(client):
    response = client.post(
        "/requests/new",
        data={
            "client_name": "Тест Клиент",
            "phone": "89990000000",
            "address": "Глазов, тестовый адрес",
            "problem_text": "Тестовая проблема",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT status, assigned_to
        FROM requests
        ORDER BY id DESC
        LIMIT 1
        """
    )
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row["status"] == "new"
    assert row["assigned_to"] is None

def test_dispatcher_can_assign_master_and_request_becomes_assigned(client):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE name = ?", ("Мастер Иван",))
    master_ivan = cur.fetchone()
    assert master_ivan is not None
    master_id = master_ivan["id"]

    current_time = datetime.utcnow().isoformat(timespec="seconds")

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
            "Назначение Тест",
            "89992223344",
            "Глазов, тест assign",
            "Проверка назначения мастера",
            "new",
            None,
            current_time,
            current_time,
        ),
    )
    request_id = cur.lastrowid
    conn.commit()
    conn.close()

    response = client.post(
        "/dispatcher/assign",
        data={"request_id": request_id, "master_id": master_id},
        follow_redirects=False,
    )

    assert response.status_code == 303

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT status, assigned_to
        FROM requests
        WHERE id = ?
        """,
        (request_id,),
    )
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row["status"] == "assigned"
    assert row["assigned_to"] == master_id

def test_complete_without_in_progress_returns_400(client):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE name = ?", ("Мастер Иван",))
    master_ivan = cur.fetchone()
    assert master_ivan is not None
    master_id = master_ivan["id"]

    current_time = datetime.utcnow().isoformat(timespec="seconds")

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
            "Некорректный переход",
            "89993334455",
            "Глазов, тест complete",
            "Проверка завершения без in_progress",
            "assigned",
            master_id,
            current_time,
            current_time,
        ),
    )
    request_id = cur.lastrowid
    conn.commit()
    conn.close()

    response = client.post(
        f"/master/{master_id}/complete",
        data={"request_id": request_id},
        follow_redirects=False,
    )

    assert response.status_code == 400

def test_second_take_returns_409(client):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE name = ?", ("Мастер Иван",))
    master_ivan = cur.fetchone()
    assert master_ivan is not None
    master_id = master_ivan["id"]

    current_time = datetime.utcnow().isoformat(timespec="seconds")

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
            "Гонка Тест",
            "89991112233",
            "Глазов, тест race",
            "Проверка повторного take",
            "assigned",
            master_id,
            current_time,
            current_time,
        ),
    )
    request_id = cur.lastrowid
    conn.commit()
    conn.close()

    first_response = client.post(
        f"/master/{master_id}/take",
        data={"request_id": request_id},
        follow_redirects=False,
    )
    assert first_response.status_code == 303

    second_response = client.post(
        f"/master/{master_id}/take",
        data={"request_id": request_id},
    )
    assert second_response.status_code == 409