from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class ContentCategories(BaseModel):
    name_en: str
    name_bn: str
    icon_name: Optional[str]=None
    gradient_start: Optional[str]=None
    gradient_end: Optional[str]=None
    description: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadContentCategories(BaseModel):
    name_en: str
    name_bn: str
    icon_name: Optional[str]=None
    gradient_start: Optional[str]=None
    gradient_end: Optional[str]=None
    description: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ContentPosts(BaseModel):
    category_id: Optional[Union[int, float]]=None
    title_en: str
    title_bn: Optional[str]=None
    body_en: str
    body_bn: Optional[str]=None
    tags: Optional[str]=None
    featured: Optional[Union[int, float]]=None
    published_at_dt: Optional[Any]=None
    cover_image_url: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    language_code: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadContentPosts(BaseModel):
    category_id: Optional[Union[int, float]]=None
    title_en: str
    title_bn: Optional[str]=None
    body_en: str
    body_bn: Optional[str]=None
    tags: Optional[str]=None
    featured: Optional[Union[int, float]]=None
    published_at_dt: Optional[Any]=None
    cover_image_url: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    language_code: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SearchHistory(BaseModel):
    query_text: str
    user_id: Optional[Union[int, float]]=None
    searched_at_dt: Optional[Any]=None


class ReadSearchHistory(BaseModel):
    query_text: str
    user_id: Optional[Union[int, float]]=None
    searched_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserBookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    post_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadUserBookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    post_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserPreferences(BaseModel):
    user_id: Optional[Union[int, float]]=None
    language_preference: Optional[str]=None
    dark_mode_enabled: Optional[Union[int, float]]=None
    updated_at_dt: Optional[Any]=None


class ReadUserPreferences(BaseModel):
    user_id: Optional[Union[int, float]]=None
    language_preference: Optional[str]=None
    dark_mode_enabled: Optional[Union[int, float]]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUserPreferences(BaseModel):
    user_id: Optional[int]=None
    language_preference: Optional[str]=None
    dark_mode_enabled: Optional[int]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostContentCategories(BaseModel):
    name_en: str = Field(..., max_length=50)
    name_bn: str = Field(..., max_length=50)
    icon_name: Optional[str]=None
    gradient_start: Optional[str]=None
    gradient_end: Optional[str]=None
    description: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutContentCategoriesId(BaseModel):
    id: str = Field(..., max_length=100)
    name_en: str = Field(..., max_length=50)
    name_bn: str = Field(..., max_length=50)
    icon_name: Optional[str]=None
    gradient_start: Optional[str]=None
    gradient_end: Optional[str]=None
    description: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserBookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    post_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserBookmarksId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    post_id: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostContentPosts(BaseModel):
    category_id: Optional[Union[int, float]]=None
    title_en: str = Field(..., max_length=255)
    title_bn: Optional[str]=None
    body_en: str = Field(..., max_length=100)
    body_bn: Optional[str]=None
    tags: Optional[str]=None
    featured: Optional[Union[int, float]]=None
    published_at_dt: Optional[str]=None
    cover_image_url: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    language_code: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutContentPostsId(BaseModel):
    id: str = Field(..., max_length=100)
    category_id: Optional[Union[int, float]]=None
    title_en: str = Field(..., max_length=255)
    title_bn: Optional[str]=None
    body_en: str = Field(..., max_length=100)
    body_bn: Optional[str]=None
    tags: Optional[str]=None
    featured: Optional[Union[int, float]]=None
    published_at_dt: Optional[str]=None
    cover_image_url: Optional[str]=None
    read_time_minutes: Optional[Union[int, float]]=None
    language_code: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSearchHistory(BaseModel):
    query_text: str = Field(..., max_length=255)
    user_id: Optional[int]=None
    searched_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSearchHistoryId(BaseModel):
    id: str = Field(..., max_length=100)
    query_text: str = Field(..., max_length=255)
    user_id: Optional[int]=None
    searched_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserPreferencesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[int]=None
    language_preference: Optional[str]=None
    dark_mode_enabled: Optional[int]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetContentCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for get_content_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteContentCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_content_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserBookmarksIdQueryParams(BaseModel):
    """Query parameter validation for get_user_bookmarks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserBookmarksIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_bookmarks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetContentPostsIdQueryParams(BaseModel):
    """Query parameter validation for get_content_posts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteContentPostsIdQueryParams(BaseModel):
    """Query parameter validation for delete_content_posts_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSearchHistoryIdQueryParams(BaseModel):
    """Query parameter validation for get_search_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSearchHistoryIdQueryParams(BaseModel):
    """Query parameter validation for delete_search_history_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserPreferencesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_preferences_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
