import pytest
from fastapi.testclient import TestClient
from app import app, todos

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_todos():
    # Reset data for each test
    todos.clear()
    import app as app_module
    app_module.id_counter = 1

def test_create_todo():
    response = client.post("/todos", json={"title": "Test Todo", "description": "Test Description"})
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == "Test Todo"
    assert data["completed"] is False

def test_list_todos():
    client.post("/todos", json={"title": "Todo 1", "description": "Desc 1"})
    client.post("/todos", json={"title": "Todo 2", "description": "Desc 2"})
    response = client.get("/todos")
    assert response.status_code == 200
    assert len(response.json()) == 2

def test_get_todo():
    client.post("/todos", json={"title": "Todo 1", "description": "Desc 1"})
    response = client.get("/todos/1")
    assert response.status_code == 200
    assert response.json()["title"] == "Todo 1"

def test_get_todo_not_found():
    response = client.get("/todos/999")
    assert response.status_code == 404

def test_update_todo():
    client.post("/todos", json={"title": "Old Title", "description": "Old Desc"})
    response = client.put("/todos/1", json={"title": "New Title", "completed": True})
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "New Title"
    assert data["completed"] is True
    assert data["description"] == "Old Desc"

def test_update_todo_not_found():
    response = client.put("/todos/999", json={"title": "New Title"})
    assert response.status_code == 404

def test_delete_todo():
    client.post("/todos", json={"title": "Todo 1", "description": "Desc 1"})
    response = client.delete("/todos/1")
    assert response.status_code == 204
    get_response = client.get("/todos/1")
    assert get_response.status_code == 404

def test_delete_todo_not_found():
    response = client.delete("/todos/999")
    assert response.status_code == 404
