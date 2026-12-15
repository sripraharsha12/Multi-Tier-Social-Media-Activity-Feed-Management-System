from fastapi import APIRouter
from pydantic import BaseModel
from database.mongo_db import db

router = APIRouter(prefix="/mongo/users", tags=["MongoDB Users"])


class UserCreate(BaseModel):
    name: str
    email: str


@router.post("/")
def create_user(user: UserCreate):

    result = db.users.insert_one({
        "name": user.name,
        "email": user.email
    })

    return {
        "message": "MongoDB user created successfully",
        "user_id": str(result.inserted_id)
    }


@router.get("/")
def get_users():

    users = list(db.users.find({}, {"_id": 1, "name": 1, "email": 1}))

    for user in users:
        user["_id"] = str(user["_id"])

    return users