from fastapi import APIRouter
from pydantic import BaseModel
from bson import ObjectId

from database.mongo_db import db


router = APIRouter(
    prefix="/mongo/activity",
    tags=["MongoDB Activity"]
)


# ============================================================
# REQUEST MODELS
# ============================================================

class ActivityCreate(BaseModel):
    user_id: str
    post_id: str


class CommentCreate(ActivityCreate):
    comment_text: str


class ReplyCreate(BaseModel):
    user_id: str
    comment_id: str
    reply_text: str


# ============================================================
# LIKE
# ============================================================

@router.post("/like")
def like_post(data: ActivityCreate):

    db.likes.insert_one({
        "user_id": data.user_id,
        "post_id": data.post_id
    })

    return {
        "message": "Post liked successfully"
    }


# ============================================================
# COMMENT
# ============================================================

@router.post("/comment")
def add_comment(data: CommentCreate):

    result = db.comments.insert_one({
        "user_id": data.user_id,
        "post_id": data.post_id,
        "comment_text": data.comment_text
    })

    return {
        "message": "Comment added successfully",
        "comment_id": str(result.inserted_id)
    }


# ============================================================
# REPLY TO COMMENT
# ============================================================

@router.post("/reply")
def add_reply(data: ReplyCreate):

    try:
        comment = db.comments.find_one({
            "_id": ObjectId(data.comment_id)
        })
    except Exception:
        return {
            "message": "Invalid comment ID"
        }

    if not comment:
        return {
            "message": "Comment not found"
        }

    result = db.comment_replies.insert_one({
        "comment_id": data.comment_id,
        "user_id": data.user_id,
        "reply_text": data.reply_text
    })

    return {
        "message": "Reply added successfully",
        "reply_id": str(result.inserted_id)
    }


# ============================================================
# SHARE
# ============================================================

@router.post("/share")
def share_post(data: ActivityCreate):

    db.shares.insert_one({
        "user_id": data.user_id,
        "post_id": data.post_id
    })

    return {
        "message": "Post shared successfully"
    }


# ============================================================
# VIEW
# ============================================================

@router.post("/view")
def view_post(data: ActivityCreate):

    db.views.insert_one({
        "user_id": data.user_id,
        "post_id": data.post_id
    })

    return {
        "message": "View recorded"
    }


# ============================================================
# GET POST ACTIVITY
# ============================================================

@router.get("/{post_id}")
def get_activity(post_id: str):

    comment_ids = [
        str(comment["_id"])
        for comment in db.comments.find(
            {"post_id": post_id},
            {"_id": 1}
        )
    ]

    return {
        "likes": db.likes.count_documents({
            "post_id": post_id
        }),

        "comments": db.comments.count_documents({
            "post_id": post_id
        }),

        "replies": db.comment_replies.count_documents({
            "comment_id": {
                "$in": comment_ids
            }
        }),

        "shares": db.shares.count_documents({
            "post_id": post_id
        }),

        "views": db.views.count_documents({
            "post_id": post_id
        })
    }