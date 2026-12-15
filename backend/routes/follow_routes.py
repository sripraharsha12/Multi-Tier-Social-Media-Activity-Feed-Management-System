from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(prefix="/follows", tags=["Follows"])

class FollowCreate(BaseModel):
    follower_id: int
    following_id: int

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
def follow_user(data: FollowCreate):
    if data.follower_id == data.following_id:
        raise HTTPException(status_code=400, detail="You cannot follow yourself")
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT name FROM users WHERE user_id=%s", (data.follower_id,))
        follower = cursor.fetchone()
        cursor.execute("SELECT user_id FROM users WHERE user_id=%s", (data.following_id,))
        if not follower or not cursor.fetchone():
            raise HTTPException(status_code=404, detail="User not found")
        cursor.execute("SELECT 1 FROM follows WHERE follower_id=%s AND following_id=%s", (data.follower_id, data.following_id))
        if cursor.fetchone():
            return {"message":"Already following", "already_following":True}
        cursor.execute("INSERT INTO follows (follower_id, following_id) VALUES (%s,%s)", (data.follower_id,data.following_id))
        ensure_notifications_table(cursor)
        cursor.execute("INSERT INTO notifications (user_id,sender_id,notification_type,notification_text) VALUES (%s,%s,%s,%s)", (data.following_id,data.follower_id,"follow",f"{follower[0]} started following you"))
        connection.commit()
        return {"message":"User followed successfully", "already_following":False}
    finally:
        cursor.close(); connection.close()

@router.delete("/")
def unfollow_user(data: FollowCreate):
    connection=get_connection(); cursor=connection.cursor()
    try:
        cursor.execute("DELETE FROM follows WHERE follower_id=%s AND following_id=%s", (data.follower_id,data.following_id))
        connection.commit()
        return {"message":"User unfollowed successfully"}
    finally:
        cursor.close(); connection.close()

@router.get("/status/{follower_id}/{following_id}")
def follow_status(follower_id:int, following_id:int):
    connection=get_connection(); cursor=connection.cursor()
    try:
        cursor.execute("SELECT 1 FROM follows WHERE follower_id=%s AND following_id=%s", (follower_id,following_id))
        return {"following": cursor.fetchone() is not None}
    finally:
        cursor.close(); connection.close()

@router.get("/followers/{user_id}")
def get_followers(user_id:int):
    connection=get_connection(); cursor=connection.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT f.follower_id,u.name,u.email,f.created_at FROM follows f JOIN users u ON f.follower_id=u.user_id WHERE f.following_id=%s ORDER BY f.created_at DESC""", (user_id,))
        return cursor.fetchall()
    finally:
        cursor.close(); connection.close()

@router.get("/{user_id}")
def get_following(user_id:int):
    connection=get_connection(); cursor=connection.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT f.following_id,u.name,u.email,f.created_at FROM follows f JOIN users u ON f.following_id=u.user_id WHERE f.follower_id=%s ORDER BY f.created_at DESC""", (user_id,))
        return cursor.fetchall()
    finally:
        cursor.close(); connection.close()
