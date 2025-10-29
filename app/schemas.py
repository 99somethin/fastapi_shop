from pydantic import BaseModel, Field, ConfigDict, EmailStr

from datetime import datetime


class CategoryCreate(BaseModel):
    name: str = Field(
        min_length=3, max_length=50, description="Название категории (3-50 символов)"
    )
    parent_id: int | None = Field(
        default=None, description="ID родительской категории, если есть"
    )


class Category(CategoryCreate):
    id: int = Field(description="Уникальный идентификатор категории")
    is_active: bool = Field(description="Активность категории")

    model_config = ConfigDict(from_attributes=True)


class ProductCreate(BaseModel):
    name: str = Field(
        min_length=3, max_length=100, description="Название товара (3-100 символов)"
    )
    description: str | None = Field(
        None, max_length=500, description="Описание товара (до 500 символов)"
    )
    price: float = Field(gt=0, description="Цена товара (больше 0)")
    image_url: str | None = Field(
        None, max_length=200, description="URL изображения товара"
    )
    stock: int = Field(ge=0, description="Количество товара на складе (0 или больше)")
    category_id: int = Field(description="ID категории, к которой относится товар")


class Product(ProductCreate):
    id: int = Field(description="Уникальный идентификатор товара")
    is_active: bool = Field(description="Активность товара")

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    email: EmailStr = Field(description="email пользователя")
    password: str = Field(min_length=8)
    role: str = Field(
        default="buyer",
        pattern="^(buyer|seller)$",
        description="Роль: 'buyer' или 'seller'",
    )

class UserLogin(BaseModel):
    email: EmailStr = Field(description="email пользователя")
    password: str = Field(min_length=8)


class User(BaseModel):
    id: int
    email: EmailStr
    is_active: bool
    role: str

    model_config = ConfigDict(from_attributes=True)


class ReviewsSchema(BaseModel):
    id: int = Field()
    user_id: int = Field()
    product_id: int = Field()
    comment: str = Field(max_length=500, description="Отзыв о товаре (до 500 символов)")
    comment_date: datetime = Field()
    grade: int = Field(gt=0, le=5)
    is_active: bool = Field(default=True)


class CreateReviewSchema(BaseModel):
    product_id: int = Field()
    comment: str | None = Field(max_length=500, description="Отзыв о товаре (до 500 символов)")
    grade: int = Field(gt=0, le=5)

    model_config = ConfigDict(from_attributes=True)
    
