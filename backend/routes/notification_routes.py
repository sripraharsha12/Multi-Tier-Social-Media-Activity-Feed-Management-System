from fastapi import APIRouter
from database.mysql_db import get_connection

router = APIRouter(prefix="/notifications", tags=["Notifications"])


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


# IMPORTANT: static routes BEFORE /{user_id}
@router.get("/unread/{user_id}")
def get_unread_count(user_id: int):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        ensure_notifications_table(cursor)

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM notifications
            WHERE user_id = %s
              AND is_read = FALSE
            """,
            (user_id,)
        )

        return {"unread_count": cursor.fetchone()[0]}

    finally:
        cursor.close()
        connection.close()


@router.put("/read/{user_id}")
def mark_notifications_read(user_id: int):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        ensure_notifications_table(cursor)

        cursor.execute(
            """
            UPDATE notifications
            SET is_read = TRUE
            WHERE user_id = %s
            """,
            (user_id,)
        )

        connection.commit()

        return {"message": "Notifications marked as read"}

    finally:
        cursor.close()
        connection.close()


@router.get("/{user_id}")
def get_notifications(user_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        ensure_notifications_table(cursor)

        cursor.execute(
            """
            SELECT
                n.notification_id,
                n.sender_id,
                COALESCE(u.name, 'Unknown User') AS sender_name,
                n.notification_type AS type,
                n.post_id,
                n.message_id,
                n.notification_text AS message,
                n.is_read,
                n.created_at
            FROM notifications n
            LEFT JOIN users u
                ON n.sender_id = u.user_id
            WHERE n.user_id = %s
            ORDER BY n.created_at DESC
            """,
            (user_id,)
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()
