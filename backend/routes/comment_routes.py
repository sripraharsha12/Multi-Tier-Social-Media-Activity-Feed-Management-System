from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(prefix="/comments", tags=["Comments"])


class CommentCreate(BaseModel):
    user_id: int
    post_id: int
    comment_text: str


class ReplyCreate(BaseModel):
    user_id: int
    comment_id: int
    reply_text: str


def ensure_notifications_table(cursor):
    cursor.execute("""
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
    """)


@router.post("/")
def create_comment(comment: CommentCreate):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        if not comment.comment_text.strip():
            raise HTTPException(status_code=400, detail="Comment cannot be empty")

        cursor.execute(
            "SELECT user_id, name FROM users WHERE user_id = %s",
            (comment.user_id,)
        )
        commenter = cursor.fetchone()

        if not commenter:
            raise HTTPException(status_code=404, detail="User not found")

        cursor.execute(
            "SELECT user_id FROM posts WHERE post_id = %s",
            (comment.post_id,)
        )
        post = cursor.fetchone()

        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        post_owner_id = post[0]

        cursor.execute(
            """
            INSERT INTO comments (user_id, post_id, comment_text)
            VALUES (%s, %s, %s)
            """,
            (comment.user_id, comment.post_id, comment.comment_text.strip())
        )

        comment_id = cursor.lastrowid

        ensure_notifications_table(cursor)

        if post_owner_id != comment.user_id:
            notification_text = (
                f"{commenter[1]} commented on your post: "
                f'"{comment.comment_text.strip()}"'
            )

            cursor.execute(
                """
                INSERT INTO notifications
                (user_id, sender_id, notification_type, post_id, notification_text)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    post_owner_id,
                    comment.user_id,
                    "comment",
                    comment.post_id,
                    notification_text[:255]
                )
            )

        connection.commit()

        return {
            "message": "Comment added successfully",
            "comment_id": comment_id,
            "commenter_name": commenter[1],
            "comment_text": comment.comment_text.strip()
        }

    finally:
        cursor.close()
        connection.close()


@router.get("/{post_id}")
def get_post_comments(post_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                c.comment_id,
                c.user_id,
                u.name AS name,
                c.post_id,
                c.comment_text,
                c.created_at
            FROM comments c
            JOIN users u ON c.user_id = u.user_id
            WHERE c.post_id = %s
            ORDER BY c.created_at ASC
            """,
            (post_id,)
        )

        comments = cursor.fetchall()

        for comment in comments:
            cursor.execute(
                """
                SELECT
                    r.reply_id,
                    r.comment_id,
                    r.user_id,
                    u.name AS name,
                    r.reply_text,
                    r.created_at
                FROM comment_replies r
                JOIN users u ON r.user_id = u.user_id
                WHERE r.comment_id = %s
                ORDER BY r.created_at ASC
                """,
                (comment["comment_id"],)
            )
            comment["replies"] = cursor.fetchall()

        return comments

    finally:
        cursor.close()
        connection.close()


@router.post("/reply")
def create_reply(reply: ReplyCreate):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        if not reply.reply_text.strip():
            raise HTTPException(status_code=400, detail="Reply cannot be empty")

        cursor.execute(
            "SELECT user_id, name FROM users WHERE user_id = %s",
            (reply.user_id,)
        )
        replier = cursor.fetchone()

        if not replier:
            raise HTTPException(status_code=404, detail="User not found")

        cursor.execute(
            """
            SELECT user_id, post_id
            FROM comments
            WHERE comment_id = %s
            """,
            (reply.comment_id,)
        )
        comment = cursor.fetchone()

        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")

        comment_owner_id = comment[0]
        post_id = comment[1]

        cursor.execute(
            """
            INSERT INTO comment_replies (comment_id, user_id, reply_text)
            VALUES (%s, %s, %s)
            """,
            (reply.comment_id, reply.user_id, reply.reply_text.strip())
        )

        reply_id = cursor.lastrowid

        ensure_notifications_table(cursor)

        if comment_owner_id != reply.user_id:
            notification_text = (
                f"{replier[1]} replied to your comment: "
                f'"{reply.reply_text.strip()}"'
            )

            cursor.execute(
                """
                INSERT INTO notifications
                (user_id, sender_id, notification_type, post_id, notification_text)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    comment_owner_id,
                    reply.user_id,
                    "reply",
                    post_id,
                    notification_text[:255]
                )
            )

        connection.commit()

        return {
            "message": "Reply added successfully",
            "reply_id": reply_id,
            "replier_name": replier[1],
            "reply_text": reply.reply_text.strip()
        }

    finally:
        cursor.close()
        connection.close()
