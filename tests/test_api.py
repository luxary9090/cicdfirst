import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_root():
    """Тест главной страницы"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "docs" in data

def test_health_check():
    """Тест проверки здоровья"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "items_count" in data

def test_create_item():
    """Тест создания товара"""
    item_data = {
        "name": "Test Item",
        "description": "Test Description",
        "price": 100.0,
        "tax": 20.0
    }
    
    response = client.post("/items", json=item_data)
    assert response.status_code == 201
    data = response.json()
    
    assert data["name"] == item_data["name"]
    assert data["price"] == item_data["price"]
    assert data["tax"] == item_data["tax"]
    assert "id" in data
    assert "created_at" in data
    assert "total_price" in data
    assert data["total_price"] == 120.0  # 100 + 20% налог

def test_get_items():
    """Тест получения списка товаров"""
    # Сначала создаем товар
    item_data = {
        "name": "Test Item 2",
        "price": 50.0
    }
    client.post("/items", json=item_data)
    
    # Получаем список
    response = client.get("/items")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

def test_get_item_by_id():
    """Тест получения товара по ID"""
    # Создаем товар
    item_data = {"name": "Test", "price": 10.0}
    create_response = client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Получаем по ID
    response = client.get(f"/items/{item_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id

def test_update_item():
    """Тест обновления товара"""
    # Создаем товар
    item_data = {"name": "Old Name", "price": 10.0}
    create_response = client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Обновляем
    updated_data = {"name": "New Name", "price": 20.0}
    response = client.put(f"/items/{item_id}", json=updated_data)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "New Name"
    assert data["price"] == 20.0

def test_delete_item():
    """Тест удаления товара"""
    # Создаем товар
    item_data = {"name": "To Delete", "price": 10.0}
    create_response = client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Удаляем
    response = client.delete(f"/items/{item_id}")
    assert response.status_code == 200
    
    # Проверяем, что удален
    get_response = client.get(f"/items/{item_id}")
    assert get_response.status_code == 404

def test_stats():
    """Тест статистики"""
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_items" in data
    assert "average_price" in data

def test_filter_items():
    """Тест фильтрации товаров"""
    # Создаем тестовые данные
    items = [
        {"name": "Item 1", "price": 10.0},
        {"name": "Item 2", "price": 50.0},
        {"name": "Item 3", "price": 100.0}
    ]
    
    for item in items:
        client.post("/items", json=item)
    
    # Фильтруем по цене
    response = client.get("/items?min_price=20&max_price=80")
    assert response.status_code == 200
    data = response.json()
    
    # Проверяем, что только Item 2 подходит
    if data:
        assert data[0]["name"] == "Item 2"

def test_pagination():
    """Тест пагинации"""
    # Создаем несколько товаров
    for i in range(15):
        client.post("/items", json={"name": f"Item {i}", "price": i * 10.0})
    
    # Первая страница
    response1 = client.get("/items?skip=0&limit=5")
    data1 = response1.json()
    assert len(data1) == 5
    
    # Вторая страница
    response2 = client.get("/items?skip=5&limit=5")
    data2 = response2.json()
    assert len(data2) == 5
    
    # Проверяем, что товары разные
    if data1 and data2:
        assert data1[0]["name"] != data2[0]["name"]
