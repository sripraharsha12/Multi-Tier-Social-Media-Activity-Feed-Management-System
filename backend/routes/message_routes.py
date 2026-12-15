from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(prefix="/messages", tags=["Messages"])


class MessageCreate(BaseModel):
    sender_id: int
    receiver_id: int
    message_text: str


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
def send_message(data: MessageCreate):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = %s",
            (data.sender_id,)
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Sender not found")

        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = %s",
            (data.receiver_id,)
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Receiver not found")

        if not data.message_text.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        cursor.execute(
            """
            INSERT INTO messages (sender_id, receiver_id, message_text)
            VALUES (%s, %s, %s)
            """,
            (
                data.sender_id,
                data.receiver_id,
                data.message_text.strip()
            )
        )

        message_id = cursor.lastrowid

        ensure_notifications_table(cursor)

        cursor.execute(
            """
            INSERT INTO notifications
            (user_id, sender_id, notification_type, message_id, notification_text)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                data.receiver_id,
                data.sender_id,
                "message",
                message_id,
                "sent you a message"
            )
        )

        connection.commit()

        return {
            "message": "Message sent successfully",
            "message_id": message_id
        }

    finally:
        cursor.close()
        connection.close()


# IMPORTANT: static route BEFORE /{user_id}/{chat_with_id}
@router.get("/conversations/{user_id}")
def get_conversations(user_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT
                u.user_id AS other_user_id,
                u.name AS other_username,
                m.message_text AS last_message,
                m.created_at
            FROM messages m
            JOIN users u
                ON u.user_id = CASE
                    WHEN m.sender_id = %s THEN m.receiver_id
                    ELSE m.sender_id
                END
            WHERE m.message_id IN (
                SELECT MAX(m2.message_id)
                FROM messages m2
                WHERE m2.sender_id = %s
                   OR m2.receiver_id = %s
                GROUP BY CASE
                    WHEN m2.sender_id = %s THEN m2.receiver_id
                    ELSE m2.sender_id
                END
            )
            ORDER BY m.created_at DESC
        """

        cursor.execute(
            query,
            (user_id, user_id, user_id, user_id)
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


@router.get("/{user_id}/{chat_with_id}")
def get_chat(user_id: int, chat_with_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                message_id,
                sender_id,
                receiver_id,
                message_text,
                created_at
            FROM messages
            WHERE
                (sender_id = %s AND receiver_id = %s)
                OR
                (sender_id = %s AND receiver_id = %s)
            ORDER BY created_at ASC, message_id ASC
            """,
            (
                user_id,
                chat_with_id,
                chat_with_id,
                user_id
            )
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
