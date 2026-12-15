from fastapi import APIRouter
from database.mongo_db import db

router = APIRouter(
    prefix="/mongo/feed",
    tags=["MongoDB Feed"]
)


@router.get("/{user_id}")
def get_feed(user_id: str):

    following = list(
        db.follows.find(
            {"follower_id": user_id},
            {"_id": 0, "following_id": 1}
        )
    )

    following_ids = [item["following_id"] for item in following]

    posts = list(
        db.posts.find(
            {"user_id": {"$in": following_ids}}
        ).sort("_id", -1)
    )

    for post in posts:
        post["_id"] = str(post["_id"])

    return posts