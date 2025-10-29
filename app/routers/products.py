from fastapi import APIRouter, Depends, HTTPException, status

from app.models.products import Products as ProductModel
from app.models.categories import Category as CategoryModel
from app.models.users import User as UserModel
from app.models.reviews import Review as ReviewModel

from app.schemas import ProductCreate, Product as ProductSchema, ReviewsSchema

from app.auth import get_current_seller

from app.db_depends import get_async_db

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from typing import List

router = APIRouter(
    prefix="/products",
    tags=["products"],
)


@router.get("/", response_model=List[ProductSchema])
async def get_all_products(db_session: AsyncSession = Depends(get_async_db)):
    """
    Возвращает список всех товаров.
    """
    stmt = select(ProductModel).where(ProductModel.is_active == True)
    db_request = await db_session.scalars(stmt)
    products = db_request.all()
    return products


@router.get("/{product_id}/reviews/", response_model=list[ReviewsSchema])
async def get_product_by_id(
    product_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Возвращает отзывы о конкретном товаре.
    """
    stmt = select(ProductModel).where(
        ProductModel.is_active == True, ProductModel.id == product_id
    )
    db_request = await db_session.scalars(stmt)
    product = db_request.first()

    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    stmt = select(ReviewModel).where(
        ReviewModel.is_active == True, ReviewModel.product_id == product.id
    )
    db_request = await db_session.scalars(stmt)
    reviews = db_request.all()

    if not reviews:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    return reviews


@router.post("/", response_model=ProductSchema, status_code=status.HTTP_201_CREATED)
async def create_product(
    new_product: ProductCreate,
    db_session: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller),
):
    """
    Создаёт новый товар.
    """
    check_category_exist_stmt = select(CategoryModel).where(
        CategoryModel.id == new_product.category_id
    )
    db_check_category_exist = await db_session.scalars(check_category_exist_stmt)
    check_category_exist = db_check_category_exist.first()

    if check_category_exist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    product = ProductModel(**new_product.model_dump(), seller_id=current_user.id)
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)
    return product


@router.get("/category/{category_id}", response_model=List[ProductSchema])
async def get_products_by_category(
    category_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Возвращает список товаров в указанной категории по её ID.
    """
    check_category_exist_stmt = select(CategoryModel).where(
        CategoryModel.id == category_id
    )
    db_check_category_exist = await db_session.scalars(check_category_exist_stmt)
    check_category_exist = db_check_category_exist.first()

    if check_category_exist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )

    stmt = select(ProductModel).where(
        ProductModel.category_id == category_id, ProductModel.is_active == True
    )
    db_products = await db_session.scalars(stmt)
    products = db_products.all()

    if len(products) == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товары с данной категорией не найдены",
        )
    return products


@router.get("/{product_id}", response_model=ProductSchema)
async def get_product(
    product_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Возвращает детальную информацию о товаре по его ID.
    """
    stmt = select(ProductModel).where(
        ProductModel.id == product_id, ProductModel.is_active == True
    )
    db_product = await db_session.scalars(stmt)
    product = db_product.first()

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Товар не найден",
        )
    return product


@router.put("/{product_id}", response_model=ProductSchema)
async def update_product(
    product_id: int,
    product: ProductCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller),
):
    """
    Обновляет товар по его ID.
    """
    """
    Обновляет товар, если он принадлежит текущему продавцу (только для 'seller').
    """
    result = await db.scalars(select(ProductModel).where(ProductModel.id == product_id))
    db_product = result.first()
    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    if db_product.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own products",
        )
    category_result = await db.scalars(
        select(CategoryModel).where(
            CategoryModel.id == product.category_id, CategoryModel.is_active == True
        )
    )
    if not category_result.first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category not found or inactive",
        )
    await db.execute(
        update(ProductModel)
        .where(ProductModel.id == product_id)
        .values(**product.model_dump())
    )
    await db.commit()
    await db.refresh(db_product)
    return db_product


@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_async_db),
    current_user: UserModel = Depends(get_current_seller),
):
    """
    Выполняет мягкое удаление товара, если он принадлежит текущему продавцу (только для 'seller').
    """
    result = await db.scalars(
        select(ProductModel).where(
            ProductModel.id == product_id, ProductModel.is_active == True
        )
    )
    product = result.first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found or inactive",
        )
    if product.seller_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own products",
        )
    await db.execute(
        update(ProductModel)
        .where(ProductModel.id == product_id)
        .values(is_active=False)
    )
    await db.commit()
    await db.refresh(product)
    return product
