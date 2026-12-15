from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(
    prefix="/likes",
    tags=["Likes"]
)


class LikeCreate(BaseModel):
    user_id: int
    post_id: int


# -----------------------------
# Like / Unlike
# -----------------------------

@router.post("/")
def toggle_like(like: LikeCreate):

    connection = get_connection()
    cursor = connection.cursor()

    # Check user
    cursor.execute(
        """
        SELECT user_id
        FROM users
        WHERE user_id = %s
        """,
        (like.user_id,)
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
        SELECT user_id
        FROM posts
        WHERE post_id = %s
        """,
        (like.post_id,)
    )

    post = cursor.fetchone()

    if not post:

        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    post_owner_id = post[0]

    # Check existing like
    cursor.execute(
        """
        SELECT like_id
        FROM likes
        WHERE user_id = %s
        AND post_id = %s
        LIMIT 1
        """,
        (
            like.user_id,
            like.post_id
        )
    )

    existing_like = cursor.fetchone()

    # -------------------------
    # UNLIKE
    # -------------------------

    if existing_like:

        cursor.execute(
            """
            DELETE FROM likes
            WHERE like_id = %s
            """,
            (existing_like[0],)
        )

        connection.commit()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM likes
            WHERE post_id = %s
            """,
            (like.post_id,)
        )

        count = cursor.fetchone()[0]

        cursor.close()
        connection.close()

        return {
            "message": "Post unliked successfully",
            "liked": False,
            "like_count": count
        }

    # -------------------------
    # LIKE
    # -------------------------

    cursor.execute(
        """
        INSERT INTO likes
        (
            user_id,
            post_id
        )
        VALUES (%s, %s)
        """,
        (
            like.user_id,
            like.post_id
        )
    )

    connection.commit()

    like_id = cursor.lastrowid

    # Notification table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            sender_id INT NOT NULL,
            notification_type VARCHAR(30) NOT NULL,
            post_id INT NULL,
            message_id INT NULL,
            notification_text VARCHAR(255) NOT NULL,
            is_read BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # Notify post owner
    if post_owner_id != like.user_id:

        cursor.execute(
            """
            INSERT INTO notifications
            (
                user_id,
                sender_id,
                notification_type,
                post_id,
                notification_text
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                post_owner_id,
                like.user_id,
                "like",
                like.post_id,
                "liked your post"
            )
        )

    connection.commit()

    # Current count
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM likes
        WHERE post_id = %s
        """,
        (like.post_id,)
    )

    count = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return {
        "message": "Post liked successfully",
        "like_id": like_id,
        "liked": True,
        "like_count": count
    }


# -----------------------------
# Get Likes
# -----------------------------

@router.get("/{post_id}")
def get_post_likes(post_id: int):

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            likes.like_id,
            likes.user_id,
            users.name,
            likes.post_id,
            likes.created_at
        FROM likes
        JOIN users
            ON likes.user_id = users.user_id
        WHERE likes.post_id = %s
        ORDER BY likes.created_at DESC
        """,
        (post_id,)
    )

    likes = cursor.fetchall()

    cursor.close()
    connection.close()

    return likes


# -----------------------------
# Like Count
# -----------------------------

@router.get("/count/{post_id}")
def get_like_count(post_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM likes
        WHERE post_id = %s
        """,
        (post_id,)
    )

    count = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return {
        "post_id": post_id,
        "like_count": count
    }


# -----------------------------
# Check Current User Like
# -----------------------------

@router.get("/status/{post_id}/{user_id}")
def get_like_status(post_id: int, user_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT like_id
        FROM likes
        WHERE post_id = %s
        AND user_id = %s
        LIMIT 1
        """,
        (
            post_id,
            user_id
        )
    )

    liked = cursor.fetchone() is not None

    cursor.close()
    connection.close()

    return {
        "post_id": post_id,
        "user_id": user_id,
        "liked": liked
    }