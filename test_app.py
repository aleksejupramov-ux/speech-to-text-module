from fastapi.testclient import TestClient
from main import app
import io

client = TestClient(app)

def test_home_page():
    """Тест 1: Главная страница доступна"""
    response = client.get("/")
    assert response.status_code == 200

def test_history_endpoint():
    """Тест 2: Эндпоинт истории БД возвращает список"""
    response = client.get("/api/history")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_invalid_file_extension():
    """Тест 3: Сервер отклоняет файлы неправильного формата"""
    fake_txt = io.BytesIO(b"Hello world")
    response = client.post(
        "/api/transcribe",
        files={"file": ("doc.txt", fake_txt, "text/plain")}
    )
    assert response.status_code == 400
    assert "не поддерживается" in response.json()["detail"]

def test_export_not_found():
    """Тест 4: Запрос несуществующей записи выдает 404"""
    response = client.get("/api/export/999999")
    assert response.status_code == 404
