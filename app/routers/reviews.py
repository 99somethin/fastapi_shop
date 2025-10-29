from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db_depends import get_async_db
from app.schemas import ReviewsSchema, CreateReviewSchema

from app.models.users import User as UserModel
from app.models.reviews import Review as ReviewModel
from app.models.products import Products as ProductModel

from app.dependencies import update_product_rating
from app.auth import get_current_buyer

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.get("/", response_model=list[ReviewsSchema])
async def get_reviews(db_session: AsyncSession = Depends(get_async_db)):
    """
    Получает все отзывы.
    """
    stmt = select(ReviewModel).where(ReviewModel.is_active == True)
    db_request = await db_session.scalars(stmt)
    reviews = db_request.all()

    if not reviews:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="There are no reviews"
        )

    return reviews


@router.post("/", response_model=ReviewsSchema)
async def create_review(
    review: CreateReviewSchema,
    user: UserModel = Depends(get_current_buyer),
    db_session: AsyncSession = Depends(get_async_db),
):
    stmt = select(ProductModel).where(
        ProductModel.id == review.product_id, ProductModel.is_active == True
    )
    db_request = await db_session.scalars(stmt)
    product = db_request.first()

    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    review = ReviewModel(**review.model_dump(), user_id=user.id)
    db_session.add(review)
    await db_session.commit()
    await db_session.refresh(review)

    await update_product_rating(db_session, product.id)

    return review


@router.delete("/{review_id}", status_code=status.HTTP_200_OK)
async def delete_review(
    review_id: int, db_session: AsyncSession = Depends(get_async_db)
):
    stmt = select(ReviewModel).where(
        ReviewModel.is_active == True, ReviewModel.id == review_id
    )
    db_request = await db_session.scalars(stmt)
    review = db_request.first()

    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    review.is_active = False
    await db_session.commit()

    return {"message": "review deleted"}
