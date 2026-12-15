import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from database.mysql_db import get_connection


router = APIRouter(
    prefix="/polls",
    tags=["Polls"]
)


class PollSetup(BaseModel):
    options: list[str]


class PollVote(BaseModel):
    user_id: int
    post_id: int
    option_index: int


def ensure_poll_votes_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS poll_votes (
            vote_id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            post_id INT NOT NULL,
            option_index INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_poll_vote (user_id, post_id)
        )
    """)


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


@router.put("/setup/{post_id}")
def setup_poll(post_id: int, data: PollSetup):
    options = [option.strip() for option in data.options if option.strip()]

    if len(options) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 poll options are required"
        )

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT post_type FROM posts WHERE post_id = %s",
            (post_id,)
        )
        post = cursor.fetchone()

        if post is None:
            raise HTTPException(status_code=404, detail="Post not found")

        if post[0] != "poll":
            raise HTTPException(status_code=400, detail="Post is not a poll")

        cursor.execute(
            "UPDATE posts SET poll_options = %s WHERE post_id = %s",
            (json.dumps(options), post_id)
        )
        connection.commit()

        return {
            "message": "Poll options saved",
            "post_id": post_id,
            "options": options
        }

    finally:
        cursor.close()
        connection.close()


# IMPORTANT: static routes are before /{post_id}
@router.get("/status/{post_id}/{user_id}")
def poll_status(post_id: int, user_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT poll_options FROM posts WHERE post_id = %s",
            (post_id,)
        )
        post = cursor.fetchone()

        if post is None:
            raise HTTPException(status_code=404, detail="Post not found")

        try:
            options = json.loads(post["poll_options"] or "[]")
        except Exception:
            options = []

        ensure_poll_votes_table(cursor)
        connection.commit()

        cursor.execute(
            """
            SELECT option_index
            FROM poll_votes
            WHERE post_id = %s AND user_id = %s
            LIMIT 1
            """,
            (post_id, user_id)
        )
        vote = cursor.fetchone()

        if vote is None:
            return {
                "voted": False,
                "option_index": None,
                "option": None
            }

        option_index = vote["option_index"]
        option = (
            options[option_index]
            if 0 <= option_index < len(options)
            else None
        )

        return {
            "voted": True,
            "option_index": option_index,
            "option": option
        }

    finally:
        cursor.close()
        connection.close()


@router.get("/{post_id}")
def get_poll(post_id: int):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT post_id, post_type, poll_options
            FROM posts
            WHERE post_id = %s
            """,
            (post_id,)
        )
        post = cursor.fetchone()

        if post is None:
            raise HTTPException(status_code=404, detail="Post not found")

        if post["post_type"] != "poll":
            raise HTTPException(status_code=400, detail="Post is not a poll")

        try:
            options = json.loads(post["poll_options"] or "[]")
        except Exception:
            options = []

        ensure_poll_votes_table(cursor)
        connection.commit()

        cursor.execute(
            """
            SELECT option_index, COUNT(*) AS vote_count
            FROM poll_votes
            WHERE post_id = %s
            GROUP BY option_index
            ORDER BY option_index
            """,
            (post_id,)
        )

        rows = cursor.fetchall()
        vote_counts = {
            row["option_index"]: row["vote_count"]
            for row in rows
        }

        votes = [
            vote_counts.get(index, 0)
            for index in range(len(options))
        ]

        return {
            "post_id": post_id,
            "options": options,
            "votes": votes,
            "total_votes": sum(votes)
        }

    finally:
        cursor.close()
        connection.close()


@router.post("/vote")
def vote_poll(data: PollVote):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT post_type, poll_options, user_id AS owner_id
            FROM posts
            WHERE post_id = %s
            """,
            (data.post_id,)
        )
        post = cursor.fetchone()

        if post is None:
            raise HTTPException(status_code=404, detail="Post not found")

        if post["post_type"] != "poll":
            raise HTTPException(status_code=400, detail="Post is not a poll")

        try:
            options = json.loads(post["poll_options"] or "[]")
        except Exception:
            options = []

        if not options:
            raise HTTPException(
                status_code=400,
                detail="Poll options are not available"
            )

        if data.option_index < 0 or data.option_index >= len(options):
            raise HTTPException(
                status_code=400,
                detail="Invalid poll option"
            )

        # Do not allow the same user to vote twice.
        ensure_poll_votes_table(cursor)
        connection.commit()

        cursor.execute(
            """
            SELECT option_index
            FROM poll_votes
            WHERE user_id = %s AND post_id = %s
            LIMIT 1
            """,
            (data.user_id, data.post_id)
        )
        existing_vote = cursor.fetchone()

        if existing_vote:
            old_index = existing_vote["option_index"]
            old_option = (
                options[old_index]
                if 0 <= old_index < len(options)
                else None
            )
            return {
                "message": "You already voted",
                "already_voted": True,
                "option_index": old_index,
                "option": old_option
            }

        cursor.execute(
            """
            INSERT INTO poll_votes (user_id, post_id, option_index)
            VALUES (%s, %s, %s)
            """,
            (data.user_id, data.post_id, data.option_index)
        )

        # Notify the poll owner when somebody else votes.
        owner_id = post["owner_id"]

        if str(owner_id) != str(data.user_id):
            ensure_notifications_table(cursor)

            cursor.execute(
                "SELECT name FROM users WHERE user_id = %s",
                (data.user_id,)
            )
            voter = cursor.fetchone()
            voter_name = voter["name"] if voter else "Someone"
            selected_option = options[data.option_index]

            notification_text = (
                f'{voter_name} voted on your poll: "{selected_option}"'
            )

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
                    owner_id,
                    data.user_id,
                    "poll_vote",
                    data.post_id,
                    notification_text[:255]
                )
            )

        connection.commit()

        return {
            "message": "Vote recorded",
            "already_voted": False,
            "option_index": data.option_index,
            "option": options[data.option_index]
        }

    except HTTPException:
        connection.rollback()
        raise
    except Exception as exc:
        connection.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Could not record poll vote: {exc}"
        )
    finally:
        cursor.close()
        connection.close()
