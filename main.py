from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import logging
import uuid
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Создаем экземпляр приложения
app = FastAPI(
    title="My FastAPI",
    description="Простое API для демонстрации",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Модель данных для запросов
class Item(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    tax: Optional[float] = None

# Модель для ответа с ID
class ItemResponse(Item):
    id: str
    created_at: str
    total_price: float
    
    class Config:
        orm_mode = True

# Хранилище данных (в памяти)
items_db = {}

# -------------------------------
# Утилитные функции
# -------------------------------
def calculate_total_price(price: float, tax: Optional[float] = None) -> float:
    """Вычисляет итоговую цену с учетом налога"""
    if tax is None:
        return price
    return price * (1 + tax / 100)

# -------------------------------
# Эндпоинты
# -------------------------------
@app.get("/")
async def root():
    """Главная страница API"""
    return {
        "message": "Добро пожаловать в My FastAPI!",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "get_items": "GET /items",
            "get_item": "GET /items/{id}",
            "create_item": "POST /items",
            "update_item": "PUT /items/{id}",
            "delete_item": "DELETE /items/{id}"
        }
    }

@app.get("/health")
async def health_check():
    """Проверка здоровья приложения"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "My FastAPI",
        "version": "1.0.0",
        "items_count": len(items_db)
    }

@app.get("/items", response_model=List[ItemResponse])
async def get_items(
    skip: int = 0,
    limit: int = 100,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None
):
    """Получить все товары с пагинацией и фильтрацией"""
    logger.info(f"Получение items: skip={skip}, limit={limit}")
    
    items = list(items_db.values())
    
    # Фильтрация по цене
    if min_price is not None:
        items = [item for item in items if item['price'] >= min_price]
    
    if max_price is not None:
        items = [item for item in items if item['price'] <= max_price]
    
    # Пагинация
    result = items[skip:skip + limit]
    
    # Добавляем расчет итоговой цены
    for item in result:
        item['total_price'] = calculate_total_price(item['price'], item.get('tax'))
    
    return result

@app.get("/items/{item_id}", response_model=ItemResponse)
async def get_item(item_id: str):
    """Получить товар по ID"""
    if item_id not in items_db:
        logger.warning(f"Item not found: {item_id}")
        raise HTTPException(status_code=404, detail="Item not found")
    
    item = items_db[item_id]
    item['total_price'] = calculate_total_price(item['price'], item.get('tax'))
    return item

@app.post("/items", response_model=ItemResponse, status_code=201)
async def create_item(item: Item):
    """Создать новый товар"""
    logger.info(f"Создание нового item: {item.name}")
    
    item_id = str(uuid.uuid4())
    item_data = item.dict()
    
    # Добавляем метаданные
    item_data.update({
        "id": item_id,
        "created_at": datetime.now().isoformat(),
        "total_price": calculate_total_price(item.price, item.tax)
    })
    
    items_db[item_id] = item_data
    logger.info(f"Item создан: {item_id}")
    
    return item_data

@app.put("/items/{item_id}", response_model=ItemResponse)
async def update_item(item_id: str, updated_item: Item):
    """Обновить существующий товар"""
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    logger.info(f"Обновление item: {item_id}")
    
    # Сохраняем существующие метаданные
    existing_data = items_db[item_id]
    
    # Обновляем данные
    item_data = updated_item.dict()
    item_data.update({
        "id": item_id,
        "created_at": existing_data['created_at'],
        "updated_at": datetime.now().isoformat(),
        "total_price": calculate_total_price(updated_item.price, updated_item.tax)
    })
    
    items_db[item_id] = item_data
    logger.info(f"Item обновлен: {item_id}")
    
    return item_data

@app.delete("/items/{item_id}")
async def delete_item(item_id: str):
    """Удалить товар по ID"""
    if item_id not in items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    
    logger.info(f"Удаление item: {item_id}")
    del items_db[item_id]
    
    return {
        "message": "Item deleted successfully",
        "item_id": item_id
    }

@app.get("/stats")
async def get_stats():
    """Статистика по товарам"""
    if not items_db:
        return {
            "total_items": 0,
            "average_price": 0,
            "total_value": 0
        }
    
    prices = [item['price'] for item in items_db.values()]
    total_value = sum(calculate_total_price(item['price'], item.get('tax')) 
                     for item in items_db.values())
    
    return {
        "total_items": len(items_db),
        "average_price": sum(prices) / len(prices),
        "min_price": min(prices),
        "max_price": max(prices),
        "total_value": round(total_value, 2),
        "last_updated": datetime.now().isoformat()
    }

# -------------------------------
# Middleware и обработчики ошибок
# -------------------------------
@app.middleware("http")
async def log_requests(request, call_next):
    """Middleware для логирования запросов"""
    logger.info(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response: {response.status_code}")
    return response

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Обработчик HTTP исключений"""
    logger.error(f"HTTP error: {exc.status_code} - {exc.detail}")
    return {
        "error": exc.detail,
        "status_code": exc.status_code,
        "path": request.url.path
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Обработчик общих исключений"""
    logger.error(f"Unexpected error: {exc}")
    return {
        "error": "Internal server error",
        "status_code": 500,
        "detail": str(exc) if app.debug else "Contact administrator"
    }

# -------------------------------
# Запуск приложения
# -------------------------------
if __name__ == "__main__":
    import uvicorn
    
    logger.info("Запуск FastAPI приложения...")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
