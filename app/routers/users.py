from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.models.users import User as UserModel
from app.schemas import UserCreate, User as UserSchema, UserLogin
from app.db_depends import get_async_db
from app.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
)
from app.config import SECRET_KEY, ALGORITHM

import jwt

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate, db_session: AsyncSession = Depends(get_async_db)
):
    """
    Регистрирует нового пользователя с ролью 'buyer' или 'seller'.
    """
    stmt = select(UserModel).where(UserModel.email == user_data.email)
    db_request = await db_session.scalars(stmt)
    email_check = db_request.first()

    if email_check is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already registered"
        )

    user = UserModel(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        role=user_data.role,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@router.post("/token")
async def login(
    user_data: UserLogin, response: Response, db: AsyncSession = Depends(get_async_db)
):
    """
    Аутентифицирует пользователя и возвращает JWT с email, role и id.
    """
    result = await db.scalars(
        select(UserModel).where(UserModel.email == user_data.email)
    )
    user = result.first()
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role, "id": user.id}
    )
    refresh_token = create_refresh_token(
        data={"sub": user.email, "role": user.role, "id": user.id}
    )

    response.set_cookie(key="access_token", value=access_token)
    response.set_cookie(key="refresh_token", value=refresh_token)

    return {"message": "currect login"}


@router.post("/refresh-token")
async def refresh_token(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_async_db),
):
    """
    Обновляет access_token с помощью refresh_token.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = request.cookies.get("refresh_token")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    result = await db.scalars(
        select(UserModel).where(UserModel.email == email, UserModel.is_active == True)
    )
    user = result.first()
    if user is None:
        raise credentials_exception

    access_token = create_access_token(
        data={"sub": user.email, "role": user.role, "id": user.id}
    )
    response.set_cookie(key="access_token", value=access_token)

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/all_users")
async def get_users(db_session: AsyncSession = Depends(get_async_db)):
    stmt = select(UserModel).where(UserModel.is_active == True)
    db_request = await db_session.scalars(stmt)
    return db_request.all()

@router.delete("/delete", status_code=status.HTTP_200_OK)
async def delete_user(id: int, db_session: AsyncSession = Depends(get_async_db)):
    await db_session.execute(delete(UserModel).where(UserModel.id == id))
    await db_session.commit()
    return {"message": "user deleted"}

