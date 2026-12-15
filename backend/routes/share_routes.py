from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(prefix="/shares", tags=["Shares"])


class ShareCreate(BaseModel):
    user_id: int
    post_id: int
    share_type: str = "direct"
    recipient_id: int | None = None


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
def create_share(share: ShareCreate):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT user_id, name FROM users WHERE user_id = %s",
            (share.user_id,)
        )
        sender = cursor.fetchone()

        if not sender:
            raise HTTPException(status_code=404, detail="User not found")

        cursor.execute(
            "SELECT user_id FROM posts WHERE post_id = %s",
            (share.post_id,)
        )
        post = cursor.fetchone()

        if not post:
            raise HTTPException(status_code=404, detail="Post not found")

        post_owner_id = post[0]

        cursor.execute(
            """
            INSERT INTO shares (user_id, post_id)
            VALUES (%s, %s)
            """,
            (share.user_id, share.post_id)
        )
        share_id = cursor.lastrowid

        ensure_notifications_table(cursor)

        # Notify original post owner.
        if post_owner_id != share.user_id:
            cursor.execute(
                """
                INSERT INTO notifications
                (user_id, sender_id, notification_type, post_id, notification_text)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    post_owner_id,
                    share.user_id,
                    "share",
                    share.post_id,
                    f"{sender[1]} shared your post"
                )
            )

        message_id = None

        # Direct share to another user = actual chat message + notification.
        if share.recipient_id is not None:
            if share.recipient_id == share.user_id:
                raise HTTPException(
                    status_code=400,
                    detail="You cannot share a post with yourself"
                )

            cursor.execute(
                "SELECT user_id, name FROM users WHERE user_id = %s",
                (share.recipient_id,)
            )
            recipient = cursor.fetchone()

            if not recipient:
                raise HTTPException(
                    status_code=404,
                    detail="Recipient not found"
                )

            message_text = f"[Shared Post #{share.post_id}] {sender[1]} shared a post with you."

            cursor.execute(
                """
                INSERT INTO messages
                (sender_id, receiver_id, message_text)
                VALUES (%s, %s, %s)
                """,
                (
                    share.user_id,
                    share.recipient_id,
                    message_text
                )
            )

            message_id = cursor.lastrowid

            cursor.execute(
                """
                INSERT INTO notifications
                (user_id, sender_id, notification_type,
                 post_id, message_id, notification_text)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    share.recipient_id,
                    share.user_id,
                    "share_message",
                    share.post_id,
                    message_id,
                    f"{sender[1]} sent you a shared post"
                )
            )

        connection.commit()

        return {
            "message": "Post shared successfully",
            "share_id": share_id,
            "message_id": message_id,
            "share_type": share.share_type,
            "recipient_id": share.recipient_id
        }

    finally:
        cursor.close()
        connection.close()
