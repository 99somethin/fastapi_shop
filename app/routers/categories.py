from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete

from fastapi import APIRouter, Depends, status, HTTPException

from app.models.categories import Category as CategoryModel
from app.db_depends import get_async_db
from app.schemas import CategoryCreate, Category as CategorySchema

from typing import List

router = APIRouter(
    prefix="/categories",
    tags=["categories"],
)


@router.get("/", response_model=List[CategorySchema])
async def get_all_categories(db_session: AsyncSession = Depends(get_async_db)):
    """
    Возвращает список всех категорий товаров.
    """
    stmt = select(CategoryModel).where(CategoryModel.is_active == True)
    recieved_categories = await db_session.scalars(stmt)
    category_objects = recieved_categories.all()
    return category_objects


@router.post("/", response_model=CategorySchema, status_code=status.HTTP_201_CREATED)
async def create_category(
    category: CategoryCreate, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Создаёт новую категорию.
    """
    if category.parent_id is not None:
        stmt = select(CategoryModel).where(
            CategoryModel.id == category.parent_id, CategoryModel.is_active == True
        )
        result = await db_session.scalars(stmt)
        parent = result.first()
        if parent is None:
            raise HTTPException(status_code=400, detail="Parent category not found")

    db_category = CategoryModel(**category.model_dump())
    db_session.add(db_category)
    await db_session.commit()
    await db_session.refresh(db_category)
    return db_category


@router.put("/{category_id}", response_model=CategorySchema)
async def update_category(
    category_id: int,
    new_category: CategoryCreate,
    db_session: AsyncSession = Depends(get_async_db),
):
    """
    Обновляет категорию по её ID.
    """
    stmt = select(CategoryModel).where(
        CategoryModel.id == category_id, CategoryModel.is_active == True
    )
    received_category_scalar = await db_session.scalars(stmt)
    received_category = received_category_scalar.first()

    if received_category is None:
        raise HTTPException(status_code=400, detail="Category not found")

    if new_category.parent_id is not None:
        stmt = select(CategoryModel).where(CategoryModel.id == new_category.parent_id)
        parent_scalar = await db_session.scalars(stmt)
        parent = parent_scalar.first()

        if parent is None:
            raise HTTPException(status_code=400, detail="Parent category not found")

    update_data = new_category.model_dump(exclude_unset=True)
    await db_session.execute(
        update(CategoryModel)
        .where(CategoryModel.id == category_id)
        .values(**update_data)
    )
    await db_session.commit()
    return received_category


@router.delete("/{category_id}", status_code=status.HTTP_200_OK)
async def disactivate_category(
    category_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Удаляет категорию по её ID.
    """
    stmt = select(CategoryModel).where(
        CategoryModel.id == category_id, CategoryModel.is_active == True
    )
    received_category_request = await db_session.scalars(stmt)
    received_category = received_category_request.first()

    if received_category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    await db_session.execute(
        update(CategoryModel)
        .where(CategoryModel.id == category_id)
        .values(is_active=False)
    )
    await db_session.commit()

    return {"status": "success", "message": "Category marked as inactive"}


@router.delete("/delete/{category_id}", status_code=status.HTTP_200_OK)
async def delete_category(
    category_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    stmt = select(CategoryModel).where(CategoryModel.id == category_id)
    received_category = db_session.scalars(stmt).first()

    if received_category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    db_session.execute(delete(CategoryModel).where(CategoryModel.id == category_id))
    db_session.commit()

    return {"status": "success", "message": "Category deleted"}
