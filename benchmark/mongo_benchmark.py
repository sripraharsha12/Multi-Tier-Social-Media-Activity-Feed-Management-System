import time
import csv
import os
from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017")
db = client["socialmedia_db"]


# ============================================================
# CURRENT DATA COUNTS
# ============================================================

def get_counts():
    collections = [
        "users",
        "posts",
        "follows",
        "likes",
        "comments",
        "comment_replies",
        "shares",
        "views"
    ]

    return {
        collection: db[collection].count_documents({})
        for collection in collections
    }


# ============================================================
# TEST 1: INSERT PERFORMANCE
# Uses a batch size derived from the CURRENT data size.
# ============================================================

def test_insert(batch_size):
    timestamp = int(time.time())

    documents = [
        {
            "name": f"MongoBenchmarkUser_{timestamp}_{i}",
            "email": f"mongobenchmark_{timestamp}_{i}@test.com",
            "benchmark_run": timestamp
        }
        for i in range(batch_size)
    ]

    start = time.perf_counter()

    db.users.insert_many(documents)

    end = time.perf_counter()

    # Remove only the temporary benchmark documents.
    db.users.delete_many({
        "benchmark_run": timestamp
    })

    return end - start


# ============================================================
# TEST 2: READ PERFORMANCE
# Reads the ACTUAL current posts.
# ============================================================

def test_read():
    start = time.perf_counter()

    for _ in range(10):
        list(
            db.posts.find(
                {},
                {
                    "_id": 1,
                    "user_id": 1,
                    "post_type": 1,
                    "caption": 1,
                    "created_at": 1
                }
            ).sort("created_at", -1)
        )

    end = time.perf_counter()

    return end - start


# ============================================================
# TEST 3: DYNAMIC FEED PERFORMANCE
# Uses the ACTUAL current follows and posts.
# ============================================================

def test_feed():
    user = db.follows.find_one(
        {},
        {"_id": 0, "follower_id": 1}
    )

    if not user:
        return 0.0

    follower_id = user["follower_id"]

    start = time.perf_counter()

    for _ in range(10):

        following_ids = [
            item["following_id"]
            for item in db.follows.find(
                {"follower_id": follower_id},
                {"_id": 0, "following_id": 1}
            )
        ]

        if following_ids:
            list(
                db.posts.find(
                    {"user_id": {"$in": following_ids}}
                ).sort("created_at", -1)
            )

    end = time.perf_counter()

    return end - start


# ============================================================
# TEST 4: ACTIVITY AGGREGATION
# Uses the ACTUAL current activity data.
# ============================================================

def test_activity():
    start = time.perf_counter()

    for _ in range(10):

        likes = {
            item["_id"]: item["count"]
            for item in db.likes.aggregate([
                {
                    "$group": {
                        "_id": "$post_id",
                        "count": {"$sum": 1}
                    }
                }
            ])
        }

        comments = {
            item["_id"]: item["count"]
            for item in db.comments.aggregate([
                {
                    "$group": {
                        "_id": "$post_id",
                        "count": {"$sum": 1}
                    }
                }
            ])
        }

        shares = {
            item["_id"]: item["count"]
            for item in db.shares.aggregate([
                {
                    "$group": {
                        "_id": "$post_id",
                        "count": {"$sum": 1}
                    }
                }
            ])
        }

        views = {
            item["_id"]: item["count"]
            for item in db.views.aggregate([
                {
                    "$group": {
                        "_id": "$post_id",
                        "count": {"$sum": 1}
                    }
                }
            ])
        }

        posts = list(
            db.posts.find(
                {},
                {
                    "_id": 1,
                    "caption": 1
                }
            )
        )

        for post in posts:
            post_id = str(post["_id"])

            _ = {
                "post_id": post_id,
                "caption": post.get("caption"),
                "likes": likes.get(post_id, 0),
                "comments": comments.get(post_id, 0),
                "shares": shares.get(post_id, 0),
                "views": views.get(post_id, 0)
            }

    end = time.perf_counter()

    return end - start


# ============================================================
# TEST 5: NESTED COMMENTS + REPLIES
#
# Logical workload:
# Post -> Comments -> Replies
#
# MongoDB uses $lookup to reproduce the join-like workload.
# The reply collection stores comment_id as a string, so the
# comment ObjectId is converted to a string for the match.
# ============================================================

def test_nested_comments():
    start = time.perf_counter()

    pipeline = [
        {
            "$lookup": {
                "from": "comment_replies",
                "let": {
                    "comment_id_string": {
                        "$toString": "$_id"
                    }
                },
                "pipeline": [
                    {
                        "$match": {
                            "$expr": {
                                "$eq": [
                                    "$comment_id",
                                    "$$comment_id_string"
                                ]
                            }
                        }
                    }
                ],
                "as": "replies"
            }
        },
        {
            "$project": {
                "_id": 1,
                "post_id": 1,
                "user_id": 1,
                "comment_text": 1,
                "replies": 1
            }
        }
    ]

    for _ in range(10):
        list(db.comments.aggregate(pipeline))

    end = time.perf_counter()

    return end - start


# ============================================================
# RUN BENCHMARK
# ============================================================

print("\n==============================================")
print("             MONGODB BENCHMARK")
print("==============================================\n")

before = get_counts()

print("CURRENT MONGODB DATA")
for key, value in before.items():
    print(f"{key:16}: {value}")

# Use the smaller current user count so the temporary insert
# workload is comparable with MySQL.
insert_batch_size = max(1, min(before["users"], 100))

print(f"\nInsert workload size: {insert_batch_size}")

print("\nRunning Insert test...")
insert_time = test_insert(insert_batch_size)

print("Running Read test...")
read_time = test_read()

print("Running Feed test...")
feed_time = test_feed()

print("Running Activity Aggregation test...")
activity_time = test_activity()

print("Running Nested Comments test...")
nested_comments_time = test_nested_comments()


# ============================================================
# DISPLAY RESULTS
# ============================================================

print("\n==============================================")
print("             BENCHMARK RESULTS")
print("==============================================\n")

print(f"Insert Time              : {insert_time:.6f} seconds")
print(f"Read Time                : {read_time:.6f} seconds")
print(f"Feed Query Time          : {feed_time:.6f} seconds")
print(f"Activity Aggregation     : {activity_time:.6f} seconds")
print(f"Nested Comments          : {nested_comments_time:.6f} seconds")


# ============================================================
# SAVE RESULTS
# ============================================================

os.makedirs("benchmark", exist_ok=True)

with open(
    "benchmark/mongo_results.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "Database",
        "Test",
        "Time_Seconds"
    ])

    writer.writerow(["MongoDB", "Insert", insert_time])
    writer.writerow(["MongoDB", "Read", read_time])
    writer.writerow(["MongoDB", "Feed", feed_time])
    writer.writerow([
        "MongoDB",
        "Activity Aggregation",
        activity_time
    ])
    writer.writerow([
        "MongoDB",
        "Nested Comments",
        nested_comments_time
    ])


# Save the data-size snapshot used for this run.
with open(
    "benchmark/mongo_data_counts.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)
    writer.writerow(["Database", "Data_Type", "Count"])

    for key, value in before.items():
        writer.writerow(["MongoDB", key, value])


print("\nResults saved to:")
print("benchmark/mongo_results.csv")
print("benchmark/mongo_data_counts.csv")

print("\nMongoDB benchmark completed successfully.")
