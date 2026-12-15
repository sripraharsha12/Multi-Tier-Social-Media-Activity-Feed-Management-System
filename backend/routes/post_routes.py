from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from database.mysql_db import get_connection
import os
import uuid
import json


router = APIRouter(
    prefix="/posts",
    tags=["Posts"]
)


# ==================================================
# UPLOAD DIRECTORY
# ==================================================

UPLOAD_DIR = "uploads"

os.makedirs(UPLOAD_DIR, exist_ok=True)


# ==================================================
# CREATE POST
# Supports:
# text
# image
# video
# poll
# ==================================================

@router.post("/")
async def create_post(
    user_id: int = Form(...),
    post_type: str = Form(...),
    caption: str = Form(""),
    poll_options: str = Form(""),
    media: UploadFile | None = File(None)
):

    # ----------------------------------------------
    # Validate post type
    # ----------------------------------------------

    allowed_types = ["text", "image", "video", "poll"]

    if post_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Invalid post type"
        )


    # ----------------------------------------------
    # Check user
    # ----------------------------------------------

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT user_id FROM users WHERE user_id = %s",
        (user_id,)
    )

    user_exists = cursor.fetchone()

    if not user_exists:

        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="User does not exist"
        )


    # ----------------------------------------------
    # Handle image / video
    # ----------------------------------------------

    media_path = None

    if post_type in ["image", "video"]:

        if media is None:
            cursor.close()
            connection.close()

            raise HTTPException(
                status_code=400,
                detail=f"Please upload a {post_type} file"
            )

        # Get file extension
        original_name = media.filename or ""
        extension = os.path.splitext(original_name)[1].lower()

        # Allowed extensions
        if post_type == "image":

            allowed_extensions = [
                ".jpg",
                ".jpeg",
                ".png",
                ".gif",
                ".webp"
            ]

        else:

            allowed_extensions = [
                ".mp4",
                ".mov",
                ".avi",
                ".mkv",
                ".webm"
            ]

        if extension not in allowed_extensions:

            cursor.close()
            connection.close()

            raise HTTPException(
                status_code=400,
                detail=f"Invalid {post_type} file format"
            )


        # Generate unique filename
        filename = f"{uuid.uuid4()}{extension}"

        file_path = os.path.join(
            UPLOAD_DIR,
            filename
        )


        # Save file
        with open(file_path, "wb") as buffer:

            while True:

                chunk = await media.read(1024 * 1024)

                if not chunk:
                    break

                buffer.write(chunk)


        media_path = file_path


    # ----------------------------------------------
    # Handle poll
    # ----------------------------------------------

    poll_data = None

    if post_type == "poll":

        if not poll_options.strip():

            cursor.close()
            connection.close()

            raise HTTPException(
                status_code=400,
                detail="Please provide poll options"
            )

        try:

            options = json.loads(poll_options)

            if not isinstance(options, list):
                raise ValueError

            if len(options) < 2:
                raise ValueError

            poll_data = json.dumps(options)

        except Exception:

            cursor.close()
            connection.close()

            raise HTTPException(
                status_code=400,
                detail="Poll options must be a valid list"
            )


    # ----------------------------------------------
    # Insert post
    # ----------------------------------------------

    query = """
        INSERT INTO posts
        (
            user_id,
            post_type,
            caption,
            media_path,
            poll_options
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    cursor.execute(
        query,
        (
            user_id,
            post_type,
            caption,
            media_path,
            poll_data
        )
    )

    connection.commit()

    post_id = cursor.lastrowid

    cursor.close()
    connection.close()


    return {
        "message": "Post created successfully",
        "post_id": post_id,
        "post_type": post_type,
        "media_path": media_path,
        "poll_options": poll_data
    }


# ==================================================
# GET ALL POSTS
# ==================================================

@router.get("/")
def get_posts():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            posts.post_id,
            posts.user_id,
            users.name,
            posts.post_type,
            posts.caption,
            posts.media_path,
            posts.poll_options,
            posts.created_at
        FROM posts
        JOIN users
        ON posts.user_id = users.user_id
        ORDER BY posts.created_at DESC
    """

    cursor.execute(query)

    posts = cursor.fetchall()

    cursor.close()
    connection.close()

    return posts


# ==================================================
# DELETE POST
# ==================================================

@router.delete("/{post_id}")
def delete_post(post_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    # Get media path before deleting
    cursor.execute(
        """
        SELECT media_path
        FROM posts
        WHERE post_id = %s
        """,
        (post_id,)
    )

    post = cursor.fetchone()

    if not post:

        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )


    # Delete database record
    cursor.execute(
        """
        DELETE FROM posts
        WHERE post_id = %s
        """,
        (post_id,)
    )

    connection.commit()


    # Delete media file if present
    media_path = post[0]

    if media_path and os.path.exists(media_path):

        try:
            os.remove(media_path)
        except:
            pass


    cursor.close()
    connection.close()


    return {
        "message": "Post deleted successfully"
    }