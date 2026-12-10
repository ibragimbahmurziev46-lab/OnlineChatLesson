from datetime import datetime
import pytest
from fastapi.testclient import TestClient
from main import app, manager

client = TestClient(app)


def test1_connect():
    with client.websocket_connect("/ws/Islam"):
        assert "Islam" in manager.active_connections


def test2_disconnect():
    with client.websocket_connect("/ws/Islam"):
        pass
    assert "Islam" not in manager.active_connections


def test3_broadcast_three():
    with (
        client.websocket_connect("/ws/Islam") as ws1,
        client.websocket_connect("/ws/Ali") as ws2,
        client.websocket_connect("/ws/Timur") as ws3,
    ):
        ws1.receive_json()
        ws1.receive_json()
        ws2.receive_json()

        ws1.send_json({"text": "Привет"})
        assert ws1.receive_json()["text"] == "Привет"
        assert ws2.receive_json()["text"] == "Привет"
        assert ws3.receive_json()["text"] == "Привет"


def test4_send_after_disconnect():
    manager.active_connections.clear()
    with (
        client.websocket_connect("/ws/Islam") as ws1,
        client.websocket_connect("/ws/Ali") as ws2,
    ):
        ws1.receive_json()
        ws3 = client.websocket_connect("/ws/Timur")
        ws3.__enter__()
        ws1.receive_json()
        ws2.receive_json()

        ws3.close()
        ws1.receive_json()
        ws2.receive_json()

        ws1.send_json({"text": "Остались вдвоем"})
        assert ws1.receive_json()["text"] == "Остались вдвоем"
        assert ws2.receive_json()["text"] == "Остались вдвоем"


def test5_duplicate_name():
    with client.websocket_connect("/ws/Islam"):
        with client.websocket_connect("/ws/Islam") as ws_dup:
            assert "занято" in ws_dup.receive_json()["text"]


def test6_message_structure():
    with (
        client.websocket_connect("/ws/Islam") as ws1,
        client.websocket_connect("/ws/Ali") as ws2,
    ):
        ws1.receive_json()
        ws1.send_json({"text": "Тест"})
        data = ws2.receive_json()

        assert data["type"] == "message"
        assert data["username"] == "Islam"
        assert data["text"] == "Тест"
        assert "timestamp" in data


def test7_timestamp():
    with (
        client.websocket_connect("/ws/Islam") as ws1,
        client.websocket_connect("/ws/Ali") as ws2,
    ):
        sys_msg = ws1.receive_json()
        ws1.send_json({"text": "Время"})
        user_msg = ws2.receive_json()

        assert datetime.fromisoformat(sys_msg["timestamp"])
        assert datetime.fromisoformat(user_msg["timestamp"])


def test8_invalid_json():
    manager.active_connections.clear()
    with (
        client.websocket_connect("/ws/Islam") as ws1,
        client.websocket_connect("/ws/Ali") as ws2,
    ):
        ws1.receive_json()

        ws_bad = client.websocket_connect("/ws/Bad")
        ws_bad.__enter__()
        ws1.receive_json()
        ws2.receive_json()

        ws_bad.send_text("не json")
        ws_bad.close()

        ws1.send_json({"text": "Работает"})
        assert ws2.receive_json()["text"] == "Работает"


def test9_utf8():
    manager.active_connections.clear()
    with (
        client.websocket_connect("/ws/Ислам") as ws1,
        client.websocket_connect("/ws/Али") as ws2,
    ):
        ws1.receive_json()
        ws1.send_json({"text": "Привет мир"})
        data = ws2.receive_json()

        assert data["username"] == "Ислам"
        assert data["text"] == "Привет мир"
