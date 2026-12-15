from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(
    prefix="/views",
    tags=["Views"]
)


class ViewCreate(BaseModel):
    user_id: int
    post_id: int


@router.post("/")
def create_view(view: ViewCreate):

    connection = get_connection()
    cursor = connection.cursor()

    # Check user
    cursor.execute(
        """
        SELECT user_id
        FROM users
        WHERE user_id = %s
        """,
        (view.user_id,)
    )

    if not cursor.fetchone():

        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Check post
    cursor.execute(
        """
        SELECT post_id
        FROM posts
        WHERE post_id = %s
        """,
        (view.post_id,)
    )

    if not cursor.fetchone():

        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    # Record view
    cursor.execute(
        """
        INSERT INTO views
        (
            user_id,
            post_id
        )
        VALUES (%s, %s)
        """,
        (
            view.user_id,
            view.post_id
        )
    )

    connection.commit()

    view_id = cursor.lastrowid

    # Get count
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM views
        WHERE post_id = %s
        """,
        (view.post_id,)
    )

    view_count = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return {
        "message": "Post view recorded",
        "view_id": view_id,
        "view_count": view_count
    }


@router.get("/{post_id}")
def get_view_count(post_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM views
        WHERE post_id = %s
        """,
        (post_id,)
    )

    view_count = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return {
        "post_id": post_id,
        "view_count": view_count
    }