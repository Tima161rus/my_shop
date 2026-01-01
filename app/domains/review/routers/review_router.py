from app.core.dependencies import get_current_active_user, get_service_factory
from app.domains.review.schemas import (ReviewSort, ReviewsCreate, ReviewsResponse, ReviewUpdate)
from app.domains.review.service import ServiceReview
from app.domains.users.models import User

from fastapi import APIRouter, File, UploadFile, status, Depends, Query, Request, Response
from typing import Annotated, Any, Literal, Optional
from fastapi_cache.decorator import cache
from fastapi_cache.coder import PickleCoder
from fastapi_cache import FastAPICache
import hashlib

router = APIRouter(prefix='/reviews', tags=['review'])

@router.get('/{review_id}', response_model=ReviewsResponse)
async def id_reviews(service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))],
                     review_id: int):
    return await service.get_review_id(review_id)

@router.get('/list_review_product/{product_id}', response_model=list[ReviewsResponse])
async def list_review_product(service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))],
                              product_id: int,
                              sort: ReviewSort = Query(default=ReviewSort.date_time),
                              desc: bool = Query(False, description='True = сортировка по убыванию'),
                              limit: int = Query(100, ge=0, le=100, description='Максимум записей'),
                              offset: int = Query(0, ge=0, description='Смещение для пагинации'),
                              ):
    return await service.list_reviews_product(product_id, sort, desc, limit, offset)


@router.get('/product/{product_id}/my', response_model=ReviewsResponse)
async def user_review(product_id: int,
                        user: Annotated[User, Depends(get_current_active_user)],
                      service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))]):
    return await service.user_review_product(product_id, user.uid)

@router.patch('/', response_model=ReviewsResponse)
async def update(revew_id: int,
                 data: ReviewUpdate,
                 user: Annotated[User, Depends(get_current_active_user)],
                 service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))]):
    
    return await service.update_review(revew_id,user.uid, data)

@router.post('/', response_model=ReviewsResponse)
async def create_review(review: Annotated[ReviewsCreate, Depends(ReviewsCreate.as_form)],
                        user: Annotated[User, Depends(get_current_active_user)],
                      service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))], 
                      file: list[UploadFile] | None = File(default=None)):
    return await service.create_reviews(user.uid, review, file)

@router.delete('/', status_code=200)
async def delete_image_review(product_id: int,
                              user: Annotated[User, Depends(get_current_active_user)],
                              name_image: str,
                              service: Annotated[ServiceReview, Depends(get_service_factory(ServiceReview))]):
    return await service.delete_image(product_id, user.uid, name_image)