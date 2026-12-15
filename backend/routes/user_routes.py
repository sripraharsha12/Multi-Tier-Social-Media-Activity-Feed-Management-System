from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.mysql_db import get_connection

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


# ==============================
# INPUT MODELS
# ==============================

class UserCreate(BaseModel):
    name: str
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    name: str
    email: str


# ==============================
# GET - Get all users
# ==============================

@router.get("/")
def get_users():

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT user_id, name, email FROM users"
    )

    users = cursor.fetchall()

    cursor.close()
    connection.close()

    return users


# ==============================
# POST - CREATE ACCOUNT
# ==============================

@router.post("/")
def create_user(user: UserCreate):

    connection = get_connection()
    cursor = connection.cursor()

    # Check whether email already exists
    cursor.execute(
        "SELECT user_id FROM users WHERE email = %s",
        (user.email,)
    )

    existing_user = cursor.fetchone()

    if existing_user:
        cursor.close()
        connection.close()

        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    query = """
        INSERT INTO users (name, email, password)
        VALUES (%s, %s, %s)
    """

    cursor.execute(
        query,
        (user.name, user.email, user.password)
    )

    connection.commit()

    user_id = cursor.lastrowid

    cursor.close()
    connection.close()

    return {
        "message": "Account created successfully",
        "user_id": user_id
    }


# ==============================
# POST - LOGIN
# ==============================

@router.post("/login")
def login_user(user: UserLogin):

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT user_id, name, email, password
        FROM users
        WHERE email = %s
    """

    cursor.execute(query, (user.email,))

    existing_user = cursor.fetchone()

    cursor.close()
    connection.close()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if existing_user["password"] != user.password:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "message": "Login successful",
        "user_id": existing_user["user_id"],
        "name": existing_user["name"],
        "email": existing_user["email"]
    }


# ==============================
# PUT - UPDATE USER
# ==============================

@router.put("/{user_id}")
def update_user(user_id: int, user: UserUpdate):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        UPDATE users
        SET name = %s, email = %s
        WHERE user_id = %s
    """

    cursor.execute(
        query,
        (user.name, user.email, user_id)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return {
        "message": "User updated successfully"
    }


# ==============================
# DELETE - DELETE USER
# ==============================

@router.delete("/{user_id}")
def delete_user(user_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        DELETE FROM users
        WHERE user_id = %s
    """

    cursor.execute(query, (user_id,))

    connection.commit()

    cursor.close()
    connection.close()

    return {
        "message": "User deleted successfully"
    }
# ==============================
# GET - FIND USER BY NAME
# ==============================

@router.get("/by-username/{name}")
def get_user_by_name(name: str):

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT user_id, name, email
        FROM users
        WHERE LOWER(name) = LOWER(%s)
        LIMIT 1
        """,
        (name,)
    )

    user = cursor.fetchone()

    cursor.close()
    connection.close()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user