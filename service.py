from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """o2EyDnM9l9iKUoYcNDMy5v5zX4CIsL8xeW8ujuEXRqA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJlbnRlcmZpbGUzODdAZ21haWwuY29tIiwgInVzZXJfaWQiOiAiZTUwZDFmN2JiNjBiNGNjMTg3YTc5OWZmM2VhZTRkZGMiLCAib3JnX2lkIjogIk5BIiwgInN0YXRlIjogInNpZ251cCIsICJyb2xlX25hbWUiOiAiTkEiLCAicm9sZV9pZCI6ICJOQSIsICJwbGFuX2lkIjogIjExNCIsICJhY2NvdW50X3ZlcmlmaWVkIjogIjEiLCAiYWNjb3VudF9zdGF0dXMiOiAiMCIsICJ1c2VyX25hbWUiOiAiZmlsZWVudGVyIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzgyODc5MTU0LCAiZXhwaXJ5X3RpbWUiOiAxNzgyODc5MTU0feTSpO8Q5B6an7C6YkeAjmHVNTq0tAXxL5dRRfAEJaahLD63wJEI5Tk9qT0gV8phYoVGJvYgEZfnmQki8bL2pws",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_ec04639d2562428286fba2fab608f68e",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_content_categories(
    request: Request,
    db: Session,
):

    query = db.query(models.ContentCategories)

    content_categories_all = query.all()
    content_categories_all = (
        [new_data.to_dict() for new_data in content_categories_all]
        if content_categories_all
        else content_categories_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_categories_all": content_categories_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_user_preferences(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserPreferences,
):
    user_id: Union[int, float] = raw_data.user_id
    language_preference: str = raw_data.language_preference
    dark_mode_enabled: Union[int, float] = raw_data.dark_mode_enabled
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "updated_at_dt": updated_at_dt,
        "dark_mode_enabled": dark_mode_enabled,
        "language_preference": language_preference,
    }
    new_user_preferences = models.UserPreferences(**record_to_be_added)
    db.add(new_user_preferences)
    db.commit()
    db.refresh(new_user_preferences)
    user_preferences_inserted_record = new_user_preferences.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_inserted_record": user_preferences_inserted_record},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_content_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContentCategories)
    query = query.filter(and_(models.ContentCategories.id == id))

    content_categories_one = query.first()

    content_categories_one = (
        (
            content_categories_one.to_dict()
            if hasattr(content_categories_one, "to_dict")
            else vars(content_categories_one)
        )
        if content_categories_one
        else content_categories_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_categories_one": content_categories_one},
    }
    return res


async def post_content_categories(
    request: Request,
    db: Session,
    raw_data: schemas.PostContentCategories,
):
    name_en: str = raw_data.name_en
    name_bn: str = raw_data.name_bn
    icon_name: str = raw_data.icon_name
    gradient_start: str = raw_data.gradient_start
    gradient_end: str = raw_data.gradient_end
    description: str = raw_data.description
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name_bn": name_bn,
        "name_en": name_en,
        "icon_name": icon_name,
        "description": description,
        "gradient_end": gradient_end,
        "created_at_dt": created_at_dt,
        "gradient_start": gradient_start,
    }
    new_content_categories = models.ContentCategories(**record_to_be_added)
    db.add(new_content_categories)
    db.commit()
    db.refresh(new_content_categories)
    content_categories_inserted_record = new_content_categories.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "content_categories_inserted_record": content_categories_inserted_record
        },
    }
    return res


async def put_content_categories_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutContentCategoriesId,
):
    id: str = raw_data.id
    name_en: str = raw_data.name_en
    name_bn: str = raw_data.name_bn
    icon_name: str = raw_data.icon_name
    gradient_start: str = raw_data.gradient_start
    gradient_end: str = raw_data.gradient_end
    description: str = raw_data.description
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ContentCategories)
    query = query.filter(and_(models.ContentCategories.id == id))
    content_categories_edited_record = query.first()

    if content_categories_edited_record:
        for key, value in {
            "id": id,
            "name_bn": name_bn,
            "name_en": name_en,
            "icon_name": icon_name,
            "description": description,
            "gradient_end": gradient_end,
            "created_at_dt": created_at_dt,
            "gradient_start": gradient_start,
        }.items():
            setattr(content_categories_edited_record, key, value)

        db.commit()

        db.refresh(content_categories_edited_record)

        content_categories_edited_record = (
            content_categories_edited_record.to_dict()
            if hasattr(content_categories_edited_record, "to_dict")
            else vars(content_categories_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_categories_edited_record": content_categories_edited_record},
    }
    return res


async def delete_content_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContentCategories)
    query = query.filter(and_(models.ContentCategories.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        content_categories_deleted = record_to_delete.to_dict()
    else:
        content_categories_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_categories_deleted": content_categories_deleted},
    }
    return res


async def get_content_posts(
    request: Request,
    db: Session,
):

    query = db.query(models.ContentPosts)

    content_posts_all = query.all()
    content_posts_all = (
        [new_data.to_dict() for new_data in content_posts_all]
        if content_posts_all
        else content_posts_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_posts_all": content_posts_all},
    }
    return res


async def get_search_history(
    request: Request,
    db: Session,
):

    query = db.query(models.SearchHistory)

    search_history_all = query.all()
    search_history_all = (
        [new_data.to_dict() for new_data in search_history_all]
        if search_history_all
        else search_history_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"search_history_all": search_history_all},
    }
    return res


async def get_user_bookmarks(
    request: Request,
    db: Session,
):

    query = db.query(models.UserBookmarks)

    user_bookmarks_all = query.all()
    user_bookmarks_all = (
        [new_data.to_dict() for new_data in user_bookmarks_all]
        if user_bookmarks_all
        else user_bookmarks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_bookmarks_all": user_bookmarks_all},
    }
    return res


async def get_user_preferences(
    request: Request,
    db: Session,
):

    query = db.query(models.UserPreferences)

    user_preferences_all = query.all()
    user_preferences_all = (
        [new_data.to_dict() for new_data in user_preferences_all]
        if user_preferences_all
        else user_preferences_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_all": user_preferences_all},
    }
    return res


async def get_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    user_preferences_one = query.first()

    user_preferences_one = (
        (
            user_preferences_one.to_dict()
            if hasattr(user_preferences_one, "to_dict")
            else vars(user_preferences_one)
        )
        if user_preferences_one
        else user_preferences_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_one": user_preferences_one},
    }
    return res


async def get_user_bookmarks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserBookmarks)
    query = query.filter(and_(models.UserBookmarks.id == id))

    user_bookmarks_one = query.first()

    user_bookmarks_one = (
        (
            user_bookmarks_one.to_dict()
            if hasattr(user_bookmarks_one, "to_dict")
            else vars(user_bookmarks_one)
        )
        if user_bookmarks_one
        else user_bookmarks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_bookmarks_one": user_bookmarks_one},
    }
    return res


async def post_user_bookmarks(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserBookmarks,
):
    user_id: Union[int, float] = raw_data.user_id
    post_id: Union[int, float] = raw_data.post_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "post_id": post_id,
        "user_id": user_id,
        "created_at_dt": created_at_dt,
    }
    new_user_bookmarks = models.UserBookmarks(**record_to_be_added)
    db.add(new_user_bookmarks)
    db.commit()
    db.refresh(new_user_bookmarks)
    user_bookmarks_inserted_record = new_user_bookmarks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_bookmarks_inserted_record": user_bookmarks_inserted_record},
    }
    return res


async def put_user_bookmarks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserBookmarksId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    post_id: Union[int, float] = raw_data.post_id
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.UserBookmarks)
    query = query.filter(and_(models.UserBookmarks.id == id))
    user_bookmarks_edited_record = query.first()

    if user_bookmarks_edited_record:
        for key, value in {
            "id": id,
            "post_id": post_id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(user_bookmarks_edited_record, key, value)

        db.commit()

        db.refresh(user_bookmarks_edited_record)

        user_bookmarks_edited_record = (
            user_bookmarks_edited_record.to_dict()
            if hasattr(user_bookmarks_edited_record, "to_dict")
            else vars(user_bookmarks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_bookmarks_edited_record": user_bookmarks_edited_record},
    }
    return res


async def delete_user_bookmarks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserBookmarks)
    query = query.filter(and_(models.UserBookmarks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_bookmarks_deleted = record_to_delete.to_dict()
    else:
        user_bookmarks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_bookmarks_deleted": user_bookmarks_deleted},
    }
    return res


async def get_content_posts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContentPosts)
    query = query.filter(and_(models.ContentPosts.id == id))

    content_posts_one = query.first()

    content_posts_one = (
        (
            content_posts_one.to_dict()
            if hasattr(content_posts_one, "to_dict")
            else vars(content_posts_one)
        )
        if content_posts_one
        else content_posts_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_posts_one": content_posts_one},
    }
    return res


async def post_content_posts(
    request: Request,
    db: Session,
    raw_data: schemas.PostContentPosts,
):
    category_id: Union[int, float] = raw_data.category_id
    title_en: str = raw_data.title_en
    title_bn: str = raw_data.title_bn
    body_en: str = raw_data.body_en
    body_bn: str = raw_data.body_bn
    tags: str = raw_data.tags
    featured: Union[int, float] = raw_data.featured
    published_at_dt: str = convert_to_datetime(raw_data.published_at_dt)
    cover_image_url: str = raw_data.cover_image_url
    read_time_minutes: Union[int, float] = raw_data.read_time_minutes
    language_code: str = raw_data.language_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "tags": tags,
        "body_bn": body_bn,
        "body_en": body_en,
        "featured": featured,
        "title_bn": title_bn,
        "title_en": title_en,
        "category_id": category_id,
        "created_at_dt": created_at_dt,
        "language_code": language_code,
        "updated_at_dt": updated_at_dt,
        "cover_image_url": cover_image_url,
        "published_at_dt": published_at_dt,
        "read_time_minutes": read_time_minutes,
    }
    new_content_posts = models.ContentPosts(**record_to_be_added)
    db.add(new_content_posts)
    db.commit()
    db.refresh(new_content_posts)
    content_posts_inserted_record = new_content_posts.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_posts_inserted_record": content_posts_inserted_record},
    }
    return res


async def put_content_posts_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutContentPostsId,
):
    id: str = raw_data.id
    category_id: Union[int, float] = raw_data.category_id
    title_en: str = raw_data.title_en
    title_bn: str = raw_data.title_bn
    body_en: str = raw_data.body_en
    body_bn: str = raw_data.body_bn
    tags: str = raw_data.tags
    featured: Union[int, float] = raw_data.featured
    published_at_dt: str = convert_to_datetime(raw_data.published_at_dt)
    cover_image_url: str = raw_data.cover_image_url
    read_time_minutes: Union[int, float] = raw_data.read_time_minutes
    language_code: str = raw_data.language_code
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.ContentPosts)
    query = query.filter(and_(models.ContentPosts.id == id))
    content_posts_edited_record = query.first()

    if content_posts_edited_record:
        for key, value in {
            "id": id,
            "tags": tags,
            "body_bn": body_bn,
            "body_en": body_en,
            "featured": featured,
            "title_bn": title_bn,
            "title_en": title_en,
            "category_id": category_id,
            "created_at_dt": created_at_dt,
            "language_code": language_code,
            "updated_at_dt": updated_at_dt,
            "cover_image_url": cover_image_url,
            "published_at_dt": published_at_dt,
            "read_time_minutes": read_time_minutes,
        }.items():
            setattr(content_posts_edited_record, key, value)

        db.commit()

        db.refresh(content_posts_edited_record)

        content_posts_edited_record = (
            content_posts_edited_record.to_dict()
            if hasattr(content_posts_edited_record, "to_dict")
            else vars(content_posts_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_posts_edited_record": content_posts_edited_record},
    }
    return res


async def delete_content_posts_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ContentPosts)
    query = query.filter(and_(models.ContentPosts.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        content_posts_deleted = record_to_delete.to_dict()
    else:
        content_posts_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"content_posts_deleted": content_posts_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """o2EyDnM9l9iKUoYcNDMy5v5zX4CIsL8xeW8ujuEXRqA="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_search_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SearchHistory)
    query = query.filter(and_(models.SearchHistory.id == id))

    search_history_one = query.first()

    search_history_one = (
        (
            search_history_one.to_dict()
            if hasattr(search_history_one, "to_dict")
            else vars(search_history_one)
        )
        if search_history_one
        else search_history_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"search_history_one": search_history_one},
    }
    return res


async def post_search_history(
    request: Request,
    db: Session,
    raw_data: schemas.PostSearchHistory,
):
    query_text: str = raw_data.query_text
    user_id: Union[int, float] = raw_data.user_id
    searched_at_dt: str = convert_to_datetime(raw_data.searched_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "query_text": query_text,
        "searched_at_dt": searched_at_dt,
    }
    new_search_history = models.SearchHistory(**record_to_be_added)
    db.add(new_search_history)
    db.commit()
    db.refresh(new_search_history)
    search_history_inserted_record = new_search_history.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"search_history_inserted_record": search_history_inserted_record},
    }
    return res


async def put_search_history_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSearchHistoryId,
):
    id: str = raw_data.id
    query_text: str = raw_data.query_text
    user_id: Union[int, float] = raw_data.user_id
    searched_at_dt: str = convert_to_datetime(raw_data.searched_at_dt)

    query = db.query(models.SearchHistory)
    query = query.filter(and_(models.SearchHistory.id == id))
    search_history_edited_record = query.first()

    if search_history_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "query_text": query_text,
            "searched_at_dt": searched_at_dt,
        }.items():
            setattr(search_history_edited_record, key, value)

        db.commit()

        db.refresh(search_history_edited_record)

        search_history_edited_record = (
            search_history_edited_record.to_dict()
            if hasattr(search_history_edited_record, "to_dict")
            else vars(search_history_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"search_history_edited_record": search_history_edited_record},
    }
    return res


async def delete_search_history_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SearchHistory)
    query = query.filter(and_(models.SearchHistory.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        search_history_deleted = record_to_delete.to_dict()
    else:
        search_history_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"search_history_deleted": search_history_deleted},
    }
    return res


async def put_user_preferences_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserPreferencesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    language_preference: str = raw_data.language_preference
    dark_mode_enabled: Union[int, float] = raw_data.dark_mode_enabled
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))
    user_preferences_edited_record = query.first()

    if user_preferences_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "updated_at_dt": updated_at_dt,
            "dark_mode_enabled": dark_mode_enabled,
            "language_preference": language_preference,
        }.items():
            setattr(user_preferences_edited_record, key, value)

        db.commit()

        db.refresh(user_preferences_edited_record)

        user_preferences_edited_record = (
            user_preferences_edited_record.to_dict()
            if hasattr(user_preferences_edited_record, "to_dict")
            else vars(user_preferences_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_edited_record": user_preferences_edited_record},
    }
    return res


async def delete_user_preferences_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserPreferences)
    query = query.filter(and_(models.UserPreferences.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_preferences_deleted = record_to_delete.to_dict()
    else:
        user_preferences_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_preferences_deleted": user_preferences_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """o2EyDnM9l9iKUoYcNDMy5v5zX4CIsL8xeW8ujuEXRqA=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
