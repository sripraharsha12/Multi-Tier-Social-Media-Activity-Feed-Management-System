from fastapi import APIRouter
from pydantic import BaseModel
from database.mongo_db import db

router = APIRouter(
    prefix="/mongo/follows",
    tags=["MongoDB Follows"]
)


class FollowCreate(BaseModel):
    follower_id: str
    following_id: str


@router.post("/")
def follow_user(follow: FollowCreate):

    db.follows.insert_one({
        "follower_id": follow.follower_id,
        "following_id": follow.following_id
    })

    return {"message": "MongoDB user followed successfully"}


@router.get("/{user_id}")
def get_following(user_id: str):

    follows = list(
        db.follows.find(
            {"follower_id": user_id},
            {"_id": 0}
        )
    )

    return follows