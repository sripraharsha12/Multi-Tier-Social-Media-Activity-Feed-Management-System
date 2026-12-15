import json
from datetime import datetime

from database.mysql_db import get_connection
from database.mongo_db import db


print("==========================================")
print("   SOCIAL MEDIA APPLICATION DATA SEED")
print("==========================================")


# ============================================================
# 1. CLEAR OLD APPLICATION DATA
# ============================================================

print("\nClearing old application data...")

# ---------- MySQL ----------
mysql_connection = get_connection()
mysql_cursor = mysql_connection.cursor()

mysql_cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

for table in [
    "notifications",
    "messages",
    "comment_replies",
    "comments",
    "likes",
    "shares",
    "views",
    "follows",
    "posts",
    "users"
]:
    mysql_cursor.execute(f"TRUNCATE TABLE {table}")

mysql_cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
mysql_connection.commit()

print("MySQL application data cleared.")


# ---------- MongoDB ----------
for collection in [
    "notifications",
    "messages",
    "comment_replies",
    "comments",
    "likes",
    "shares",
    "views",
    "follows",
    "posts",
    "users"
]:
    db[collection].delete_many({})

print("MongoDB application data cleared.")


# ============================================================
# 2. CREATE USERS
# ============================================================

users = [
    ("Rahul", "rahul@test.com", "test123"),
    ("Priya", "priya@test.com", "test123"),
    ("Arjun", "arjun@test.com", "test123"),
    ("Sneha", "sneha@test.com", "test123"),
    ("Kiran", "kiran@test.com", "test123")
]

mysql_user_ids = {}
mongo_user_ids = {}


print("\nCreating users...")


for name, email, password in users:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO users
        (name, email, password)
        VALUES (%s, %s, %s)
        """,
        (name, email, password)
    )

    mysql_user_ids[name] = mysql_cursor.lastrowid

    # ---------- MongoDB ----------
    result = db.users.insert_one({
        "name": name,
        "email": email
    })

    mongo_user_ids[name] = str(result.inserted_id)


mysql_connection.commit()

print("Users created: 5")


# ============================================================
# 3. CREATE POSTS
# ============================================================

posts = [
    ("Rahul", "text", "Hello everyone! Welcome to our social media app."),
    ("Priya", "text", "Learning databases is becoming interesting!"),
    ("Arjun", "text", "Working on my new project today."),
    ("Sneha", "text", "Had a great day!"),
    ("Kiran", "text", "Exploring MySQL and MongoDB."),
    ("Rahul", "poll", "Which database do you prefer?"),
    ("Priya", "poll", "What type of post do you like?"),
    ("Arjun", "text", "Dynamic feeds make social media interesting.")
]

mysql_post_ids = {}
mongo_post_ids = {}


print("Creating posts...")


for index, (user_name, post_type, caption) in enumerate(posts, start=1):

    # ---------- MySQL ----------
    poll_options = None

    if post_type == "poll":

        if index == 6:
            poll_options = json.dumps([
                "MySQL",
                "MongoDB",
                "Both"
            ])

        elif index == 7:
            poll_options = json.dumps([
                "Text",
                "Image",
                "Video",
                "Poll"
            ])

    mysql_cursor.execute(
        """
        INSERT INTO posts
        (
            user_id,
            post_type,
            caption,
            media_path,
            poll_options
        )
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            mysql_user_ids[user_name],
            post_type,
            caption,
            None,
            poll_options
        )
    )

    mysql_post_ids[index] = mysql_cursor.lastrowid

    # ---------- MongoDB ----------
    mongo_post = {
        "user_id": mongo_user_ids[user_name],
        "post_type": post_type,
        "caption": caption,
        "created_at": datetime.now()
    }

    if poll_options:
        mongo_post["poll_options"] = json.loads(poll_options)

    result = db.posts.insert_one(mongo_post)

    mongo_post_ids[index] = str(result.inserted_id)


mysql_connection.commit()

print("Posts created: 8")


# ============================================================
# 4. CREATE FOLLOWS
# ============================================================

follows = [
    ("Rahul", "Priya"),
    ("Rahul", "Arjun"),
    ("Priya", "Rahul"),
    ("Priya", "Sneha"),
    ("Arjun", "Rahul"),
    ("Arjun", "Kiran"),
    ("Sneha", "Priya"),
    ("Kiran", "Rahul")
]


print("Creating follow relationships...")


for follower, following in follows:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO follows
        (follower_id, following_id)
        VALUES (%s, %s)
        """,
        (
            mysql_user_ids[follower],
            mysql_user_ids[following]
        )
    )

    # ---------- MongoDB ----------
    db.follows.insert_one({
        "follower_id": mongo_user_ids[follower],
        "following_id": mongo_user_ids[following]
    })


mysql_connection.commit()

print("Follows created: 8")


# ============================================================
# 5. CREATE LIKES
# ============================================================

likes = [
    ("Rahul", 2),
    ("Arjun", 1),
    ("Sneha", 1),
    ("Kiran", 2),
    ("Rahul", 3),
    ("Priya", 3),
    ("Sneha", 3),
    ("Kiran", 4),
    ("Rahul", 5),
    ("Arjun", 5),
    ("Priya", 8),
    ("Sneha", 8)
]


print("Creating likes...")


for user_name, post_number in likes:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO likes
        (user_id, post_id)
        VALUES (%s, %s)
        """,
        (
            mysql_user_ids[user_name],
            mysql_post_ids[post_number]
        )
    )

    # ---------- MongoDB ----------
    db.likes.insert_one({
        "user_id": mongo_user_ids[user_name],
        "post_id": mongo_post_ids[post_number]
    })


mysql_connection.commit()

print("Likes created: 12")


# ============================================================
# 6. CREATE COMMENTS
# ============================================================

comments = [
    ("Rahul", 2, "This is really interesting!"),
    ("Arjun", 2, "I agree with you."),
    ("Sneha", 1, "Welcome everyone!"),
    ("Kiran", 5, "MySQL and MongoDB are both useful."),
    ("Priya", 5, "Great comparison."),
    ("Rahul", 8, "Dynamic feeds are important."),
    ("Sneha", 8, "I want to learn more about this."),
    ("Arjun", 6, "I prefer both databases.")
]

mysql_comment_ids = {}
mongo_comment_ids = {}


print("Creating comments...")


for index, (user_name, post_number, comment_text) in enumerate(
    comments,
    start=1
):

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO comments
        (user_id, post_id, comment_text)
        VALUES (%s, %s, %s)
        """,
        (
            mysql_user_ids[user_name],
            mysql_post_ids[post_number],
            comment_text
        )
    )

    mysql_comment_ids[index] = mysql_cursor.lastrowid

    # ---------- MongoDB ----------
    result = db.comments.insert_one({
        "user_id": mongo_user_ids[user_name],
        "post_id": mongo_post_ids[post_number],
        "comment_text": comment_text,
        "created_at": datetime.now()
    })

    mongo_comment_ids[index] = str(result.inserted_id)


mysql_connection.commit()

print("Comments created: 8")


# ============================================================
# 7. CREATE NESTED COMMENT REPLIES
# ============================================================

replies = [
    (1, "Priya", "Thank you!"),
    (1, "Kiran", "I also found it useful."),
    (2, "Rahul", "Exactly!"),
    (4, "Sneha", "Yes, both have different strengths."),
    (5, "Arjun", "Glad you liked it."),
    (6, "Priya", "Definitely!")
]


print("Creating nested comment replies...")


for comment_number, user_name, reply_text in replies:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO comment_replies
        (comment_id, user_id, reply_text)
        VALUES (%s, %s, %s)
        """,
        (
            mysql_comment_ids[comment_number],
            mysql_user_ids[user_name],
            reply_text
        )
    )

    # ---------- MongoDB ----------
    db.comment_replies.insert_one({
        "comment_id": mongo_comment_ids[comment_number],
        "user_id": mongo_user_ids[user_name],
        "reply_text": reply_text,
        "created_at": datetime.now()
    })


mysql_connection.commit()

print("Comment replies created: 6")


# ============================================================
# 8. CREATE SHARES
# ============================================================

shares = [
    ("Priya", 1),
    ("Arjun", 2),
    ("Sneha", 3),
    ("Kiran", 4),
    ("Rahul", 5),
    ("Priya", 8)
]


print("Creating shares...")


for user_name, post_number in shares:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO shares
        (user_id, post_id)
        VALUES (%s, %s)
        """,
        (
            mysql_user_ids[user_name],
            mysql_post_ids[post_number]
        )
    )

    # ---------- MongoDB ----------
    db.shares.insert_one({
        "user_id": mongo_user_ids[user_name],
        "post_id": mongo_post_ids[post_number]
    })


mysql_connection.commit()

print("Shares created: 6")


# ============================================================
# 9. CREATE VIEWS
# ============================================================

views = [
    ("Rahul", 1),
    ("Priya", 1),
    ("Arjun", 1),
    ("Sneha", 1),

    ("Rahul", 2),
    ("Arjun", 2),
    ("Kiran", 2),

    ("Rahul", 3),
    ("Priya", 3),
    ("Sneha", 3),

    ("Kiran", 4),
    ("Rahul", 5),

    ("Priya", 6),
    ("Arjun", 7),

    ("Rahul", 8),
    ("Sneha", 8)
]


print("Creating views...")


for user_name, post_number in views:

    # ---------- MySQL ----------
    mysql_cursor.execute(
        """
        INSERT INTO views
        (user_id, post_id)
        VALUES (%s, %s)
        """,
        (
            mysql_user_ids[user_name],
            mysql_post_ids[post_number]
        )
    )

    # ---------- MongoDB ----------
    db.views.insert_one({
        "user_id": mongo_user_ids[user_name],
        "post_id": mongo_post_ids[post_number]
    })


mysql_connection.commit()

print("Views created: 16")


# ============================================================
# 10. FINAL COUNTS
# ============================================================

print()
print("==========================================")
print("        DATA SEED COMPLETED")
print("==========================================")

print("\nMYSQL")
print("------------------------------------------")

for table in [
    "users",
    "posts",
    "follows",
    "likes",
    "comments",
    "comment_replies",
    "shares",
    "views"
]:
    mysql_cursor.execute(
        f"SELECT COUNT(*) FROM {table}"
    )

    count = mysql_cursor.fetchone()[0]

    print(f"{table:<20}: {count}")


print("\nMONGODB")
print("------------------------------------------")

for collection in [
    "users",
    "posts",
    "follows",
    "likes",
    "comments",
    "comment_replies",
    "shares",
    "views"
]:
    count = db[collection].count_documents({})

    print(f"{collection:<20}: {count}")


print("\n==========================================")
print("MySQL and MongoDB application data ready.")
print("==========================================")


# ============================================================
# CLOSE MYSQL
# ============================================================

mysql_cursor.close()
mysql_connection.close()