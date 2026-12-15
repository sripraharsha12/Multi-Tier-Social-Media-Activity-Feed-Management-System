from fastapi import APIRouter
from database.mysql_db import get_connection

router = APIRouter(
    prefix="/feed",
    tags=["Feed"]
)


@router.get("/{user_id}")
def get_feed(user_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT DISTINCT
            posts.post_id,
            posts.user_id,
            users.name,
            posts.post_type,
            posts.caption,
            posts.media_path,
            posts.poll_options,
            posts.created_at,

            (
                SELECT COUNT(*)
                FROM likes
                WHERE likes.post_id = posts.post_id
            ) AS likes,

            (
                SELECT COUNT(*)
                FROM comments
                WHERE comments.post_id = posts.post_id
            ) AS comments,

            (
                SELECT COUNT(*)
                FROM shares
                WHERE shares.post_id = posts.post_id
            ) AS shares,

            (
                SELECT COUNT(*)
                FROM views
                WHERE views.post_id = posts.post_id
            ) AS views

        FROM posts

        JOIN users
            ON posts.user_id = users.user_id

        LEFT JOIN follows
            ON posts.user_id = follows.following_id
            AND follows.follower_id = %s

        WHERE
            posts.user_id = %s
            OR follows.follower_id IS NOT NULL

        ORDER BY posts.created_at DESC
    """

    cursor.execute(
        query,
        (
            user_id,
            user_id
        )
    )

    feed = cursor.fetchall()

    cursor.close()
    connection.close()

    return feed