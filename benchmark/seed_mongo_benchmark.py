from pymongo import MongoClient
from datetime import datetime

client = MongoClient("mongodb://localhost:27017")
db = client["socialmedia_db"]

print("====================================")
print("   MONGODB BENCHMARK DATA SEED")
print("====================================")

# Get existing users
users = list(db.users.find().limit(10))

if len(users) < 2:
    print("Not enough users in MongoDB.")
    print("Please create at least 2 MongoDB users first.")
    raise SystemExit

# Convert ObjectIds to strings because your existing
# MongoDB routes store user_id as strings.
user_ids = [str(user["_id"]) for user in users]

print(f"Using {len(user_ids)} existing users.")

# --------------------------------------------------
# 1. CREATE POSTS
# --------------------------------------------------

existing_posts = db.posts.count_documents({})

if existing_posts == 0:

    posts = []

    for i in range(100):
        posts.append({
            "user_id": user_ids[i % len(user_ids)],
            "post_type": "text",
            "caption": f"Benchmark post {i + 1}",
            "created_at": datetime.now()
        })

    result = db.posts.insert_many(posts)

    post_ids = [str(post_id) for post_id in result.inserted_ids]

    print(f"Posts created: {len(post_ids)}")

else:
    existing = list(
        db.posts.find().limit(100)
    )

    post_ids = [str(post["_id"]) for post in existing]

    print(f"Existing posts used: {len(post_ids)}")


# --------------------------------------------------
# 2. CREATE FOLLOWS
# --------------------------------------------------

if db.follows.count_documents({}) == 0:

    follows = []

    main_user = user_ids[0]

    for user_id in user_ids[1:]:
        follows.append({
            "follower_id": main_user,
            "following_id": user_id
        })

    if follows:
        db.follows.insert_many(follows)

    print(f"Follows created: {len(follows)}")

else:
    print(
        f"Existing follows used: "
        f"{db.follows.count_documents({})}"
    )


# --------------------------------------------------
# 3. CREATE LIKES
# --------------------------------------------------

if db.likes.count_documents({}) == 0:

    likes = []

    for i, post_id in enumerate(post_ids):
        likes.append({
            "user_id": user_ids[(i + 1) % len(user_ids)],
            "post_id": post_id
        })

    db.likes.insert_many(likes)

    print(f"Likes created: {len(likes)}")

else:
    print(
        f"Existing likes used: "
        f"{db.likes.count_documents({})}"
    )


# --------------------------------------------------
# 4. CREATE COMMENTS
# --------------------------------------------------

if db.comments.count_documents({}) == 0:

    comments = []

    for i, post_id in enumerate(post_ids):
        comments.append({
            "user_id": user_ids[(i + 2) % len(user_ids)],
            "post_id": post_id,
            "comment_text": f"Benchmark comment {i + 1}",
            "created_at": datetime.now()
        })

    db.comments.insert_many(comments)

    print(f"Comments created: {len(comments)}")

else:
    print(
        f"Existing comments used: "
        f"{db.comments.count_documents({})}"
    )


# --------------------------------------------------
# 5. CREATE SHARES
# --------------------------------------------------

if db.shares.count_documents({}) == 0:

    shares = []

    for i, post_id in enumerate(post_ids):
        shares.append({
            "user_id": user_ids[(i + 3) % len(user_ids)],
            "post_id": post_id
        })

    db.shares.insert_many(shares)

    print(f"Shares created: {len(shares)}")

else:
    print(
        f"Existing shares used: "
        f"{db.shares.count_documents({})}"
    )


# --------------------------------------------------
# 6. CREATE VIEWS
# --------------------------------------------------

if db.views.count_documents({}) == 0:

    views = []

    for i, post_id in enumerate(post_ids):
        views.append({
            "user_id": user_ids[(i + 4) % len(user_ids)],
            "post_id": post_id
        })

    db.views.insert_many(views)

    print(f"Views created: {len(views)}")

else:
    print(
        f"Existing views used: "
        f"{db.views.count_documents({})}"
    )


print()
print("====================================")
print("   MONGODB DATA READY")
print("====================================")

print("Users    :", db.users.count_documents({}))
print("Posts    :", db.posts.count_documents({}))
print("Follows  :", db.follows.count_documents({}))
print("Likes    :", db.likes.count_documents({}))
print("Comments :", db.comments.count_documents({}))
print("Shares   :", db.shares.count_documents({}))
print("Views    :", db.views.count_documents({}))

print()
print("MongoDB benchmark dataset created successfully.")