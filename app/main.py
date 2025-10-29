from fastapi import FastAPI

from app.routers import categories, products, users, reviews

from app.config import settings

app = FastAPI(title="FastApi интернет лавка", version="0.0.1")

app.include_router(categories.router)
app.include_router(products.router)
app.include_router(users.router)
app.include_router(reviews.router)

@app.get("/")
async def root():
    """
    Корневой маршрут, подтверждающий, что API работает.
    """

    return {"message": "Добро пожаловать в API интернет-магазина!"}
