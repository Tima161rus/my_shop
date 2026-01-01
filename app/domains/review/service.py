from __future__ import annotations
from datetime import datetime
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4
from app.domains.review.repository import RepositoryReview
from app.domains.review.models import Review
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException, status
from fastapi import UploadFile
import aiofiles
from sqlalchemy import column


from app.domains.review.schemas import ReviewSort, ReviewUpdate, ReviewsCreate



PATH_BASE = Path(__file__).parent.parent.parent.parent
MAIN_DIR = PATH_BASE / 'media' / 'reviews'
MAX_SIZE = 1024*1024*5
CHUNK_SIZE = 1024*3
MAX_FILES = 5
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


class ServiceReview:

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RepositoryReview(self.db)

    async def get_review_id(self, review_id: int) -> Review:
        review = await self.repo.id_reviews_db(review_id)

        if not review:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Отзыва не существует'
            )
        #Временная нормализация (приведение словаря к списку)
        if review.images is None:
            review.images = []
        elif isinstance(review.images, dict):
            review.images = [review.images]
        return review

    async def user_review_product(self, product_id: int, uid: UUID) -> Review:
        try:
            user_reviews = await self.repo.user_review_db(product_id, uid)
            if not user_reviews:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='Отзыва не существует'
                )
            return user_reviews

        except HTTPException:
            raise

        except SQLAlchemyError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных'
            )

        except Exception:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка сервера'
            )

    async def get_user_review_or_none(self, product_id: int, uid: UUID) -> Review | None:
        return await self.repo.user_review_db(product_id, uid)
    
    
    def _filter_sort(self, column: ReviewSort, is_desc: bool):

        sort_map = {
                        ReviewSort.date_time: Review.date_time,
                        ReviewSort.rating: Review.rating,
                        ReviewSort.vote_score: Review.vote_score,
                    }

        col = sort_map[column]
        return col.desc() if is_desc else col
    
    async def list_reviews_product(self, product_id: int, sort: ReviewSort, desc: bool, limit: int, offset: int) -> list[Review]:
        try:
            limit = max(1, min(limit, 100))
            offset = max(0, offset)
            filters_colum = self._filter_sort(sort, desc)

            #Временная нормализация (приведение словаря к списку)
            reviews =  await self.repo.list_reviews_product_db(product_id, filters_colum, limit, offset)
            for r in reviews:
                if r.images is None:
                    r.images = []
                elif isinstance(r.images, dict):
                    r.images = [r.images]

            return reviews

        except SQLAlchemyError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных'
            )

        except Exception as e :
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f'Ошибка сервера: {e}'
            )

    async def _save_image(self, user_uid: UUID, product_id: int, files: list[UploadFile]):
        try:
            if files and len(files) > MAX_FILES:
                raise HTTPException(413, "Максимум 5 файлов")
            list_image_name = []

            # Создаем папку если нет
            MAIN_DIR.mkdir(parents=True, exist_ok=True)

            for image in files:
                filename = (image.filename or "").strip()
                ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
                if image.content_type not in ALLOWED_CONTENT_TYPES:
                    raise HTTPException(
                        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                        detail="Разрешены только изображения: JPEG/PNG/WEBP"
                    )
                if ext and ext not in ALLOWED_EXTENSIONS:
                    raise HTTPException(415, "Неверное расширение файла")
                
                if not ext:
                    ext = {
                        "image/jpeg": "jpg",
                        "image/png": "png",
                        "image/webp": "webp",
                    }[image.content_type]

                # Создаем уникальное имя для каждого файла
                name_image = f'Product_id_{product_id}_User_uid_{user_uid}_{uuid4().hex[:8]}.{ext}'
                DIR_IMAGE = MAIN_DIR / name_image
                
                all_size = 0
                try:
                    async with aiofiles.open(DIR_IMAGE, 'wb') as new_image:
                        while True:
                            chunk = await image.read(CHUNK_SIZE)
                            if not chunk:  # Если chunk пустой - файл закончился
                                break
                                
                            all_size += len(chunk)
                            if all_size > MAX_SIZE:
                                raise HTTPException(
                                    status_code=status.HTTP_413_CONTENT_TOO_LARGE, 
                                    detail=f'Max size file 5mb'
                                )
                            
                            await new_image.write(chunk)
                finally:
                    await image.close()
                    
                    # Собираем информацию о файле
                image_info = {
                    'name': name_image,
                    'type': image.content_type,
                    'size': all_size,
                    "path": str(DIR_IMAGE),
                }
                list_image_name.append(image_info)
                
            return list_image_name
        
        except HTTPException:
            raise

        except Exception:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка при сохранении файла'
            )

    async def create_reviews(self, user_uid: UUID, review: ReviewsCreate, file: list[UploadFile] | None) -> Review:
        save_image = None
        try:
            reviews_user = await self.get_user_review_or_none(review.product_id, user_uid)
            if reviews_user:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail='Вы уже оставили отзыв на этот товар'
                )

            if file:
                save_image = await self._save_image(user_uid, review.product_id, file)

            dict_review = review.model_dump()
            return await self.repo.create_review_db(user_uid, dict_review, save_image)

        except HTTPException:
            # если успели сохранить файлы — чистим
            if save_image:
                for f in save_image:
                    try:
                        Path(f["path"]).unlink(missing_ok=True)
                    except Exception:
                        pass
            raise

        except SQLAlchemyError:
            if save_image:
                for f in save_image:
                    try:
                        Path(f["path"]).unlink(missing_ok=True)
                    except Exception:
                        pass
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка базы данных при создании отзыва'
            )

        except Exception:
            if save_image:
                for f in save_image:
                    try:
                        Path(f["path"]).unlink(missing_ok=True)
                    except Exception:
                        pass
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Ошибка сервера при создании отзыва'
            )
    
    async def update_review(self, review_id: int, user_uid: UUID, data: ReviewUpdate):
        try:
            review = await self.get_review_id(review_id)

            if review.user_uid != user_uid:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Отзыв вам не принадлежит"
                )

            data_dict = data.model_dump(exclude_unset=True)
            return await self.repo.update_review_db(review, data_dict)

        except HTTPException:
            raise

        except SQLAlchemyError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Ошибка базы данных при обновлении отзыва"
            )

        except Exception:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Ошибка сервера при обновлении отзыва"
            )
        

    async def delete_image(self, product_id: int, user_uid: UUID, name_image: str):
            try:
                review = await self.user_review_product(product_id, user_uid)
                images = review.images or []

                if not images:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Изображений нет"
                    )

                for index, image in enumerate(images):
                    if image['name'] == name_image:
                        await self.repo.delete_review_image_db(review, index)
                        try:
                            Path(image["path"]).unlink(missing_ok=True)
                        except Exception:
                            pass
                        return {"status": "ok"}

                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Изображение не найдено"
                )

            except HTTPException:
                raise

            except SQLAlchemyError:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Ошибка базы данных при удалении изображения"
                )

            except Exception:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Ошибка сервера при удалении изображения"
                )
    
        
    
