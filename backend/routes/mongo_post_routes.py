from fastapi import APIRouter
from pydantic import BaseModel
from database.mongo_db import db

router = APIRouter(
    prefix="/mongo/posts",
    tags=["MongoDB Posts"]
)


class PostCreate(BaseModel):
    user_id: str
    post_type: str
    caption: str | None = None


@router.post("/")
def create_post(post: PostCreate):

    result = db.posts.insert_one({
        "user_id": post.user_id,
        "post_type": post.post_type,
        "caption": post.caption
    })

    return {
        "message": "MongoDB post created successfully",
        "post_id": str(result.inserted_id)
    }


@router.get("/")
def get_posts():

    posts = list(
        db.posts.find().sort("_id", -1)
    )

    for post in posts:
        post["_id"] = str(post["_id"])

    return posts