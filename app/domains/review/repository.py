from app.domains.review.models import Review
from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from uuid import UUID


class RepositoryReview:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def id_reviews_db(self, id: int) -> Review | None:
        try:
            return await self.db.scalar(select(Review).where(Review.id == id))
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"DB error in id_reviews_db: {e}") from e

    async def user_review_db(self, product_id: int, uid: UUID) -> Review | None:
        try:
            return await self.db.scalar(
                select(Review).where(
                    Review.user_uid == uid,
                    Review.product_id == product_id
                )
            )
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"DB error in user_review_db: {e}") from e

    async def list_reviews_product_db(self, product_id: int, filters: ColumnElement, limit: int, offset: int) -> list[Review]:
        try:
            res = await self.db.scalars(select(Review).
                                        where(Review.product_id == product_id).
                                        order_by(filters).
                                        limit(limit).
                                        offset(offset))
            return list(res)
        except SQLAlchemyError as e:
            raise SQLAlchemyError(f"DB error in list_reviews_product_db: {e}") from e

    async def create_review_db(self, user_uid: UUID, dict_review: dict, file: list | None) -> Review:
        review_create = Review(
            user_uid=user_uid,
            product_id=dict_review["product_id"],
            description=dict_review["description"],
            rating=dict_review["rating"],
            images=file if file else []
        )
        self.db.add(review_create)

        try:
            await self.db.commit()
            await self.db.refresh(review_create)
            return review_create
        
        except SQLAlchemyError as e:
            await self.db.rollback()
            raise SQLAlchemyError(f"DB error in create_review_db: {e}") from e
        
        except Exception as e:
            # на случай неожиданных ошибок (например, проблемы сериализации JSONB)
            await self.db.rollback()
            raise RuntimeError(f"Unexpected error in create_review_db: {e}") from e

    async def update_review_db(self, review: Review, data: dict) -> Review:
        try:
            for key, value in data.items():
                setattr(review, key, value)

            await self.db.commit()
            await self.db.refresh(review)
            return review

        except SQLAlchemyError as e:
            await self.db.rollback()
            raise SQLAlchemyError(f"DB error in update_review_db: {e}") from e
        except Exception as e:
            await self.db.rollback()
            raise RuntimeError(f"Unexpected error in update_review_db: {e}") from e

    async def delete_review_image_db(self, review: Review, index: int) -> Review:
        try:
            images = review.images or []

            if index < 0 or index >= len(images):
                raise IndexError("image index out of range")

            images.pop(index)
            review.images = images  

            await self.db.commit()
            await self.db.refresh(review)
            return review

        except SQLAlchemyError as e:
            await self.db.rollback()
            raise SQLAlchemyError(f"DB error in delete_review_image_db: {e}") from e
        except Exception as e:
            await self.db.rollback()
            raise RuntimeError(f"Unexpected error in delete_review_image_db: {e}") from e
