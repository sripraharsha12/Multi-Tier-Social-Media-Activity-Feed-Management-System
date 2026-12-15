import time
import csv
import os
import uuid

import mysql.connector
from pymongo import MongoClient
from dotenv import load_dotenv


# ============================================================
# SETTINGS
# ============================================================

load_dotenv()

# Same workload for BOTH databases
USER_COUNT = 20
POST_COUNT = 50
FOLLOW_COUNT = 60
LIKE_COUNT = 200
COMMENT_COUNT = 100
REPLY_COUNT = 150
SHARE_COUNT = 100
VIEW_COUNT = 300

# Same number of repetitions for every test
REPEATS = 10

RUN_ID = uuid.uuid4().hex[:10]


# ============================================================
# MYSQL CONNECTION
# ============================================================

def get_mysql_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        port=int(os.getenv("MYSQL_PORT"))
    )


# ============================================================
# MONGODB CONNECTION
# ============================================================

mongo_client = MongoClient("mongodb://localhost:27017")
mongo_db = mongo_client["socialmedia_db"]


# ============================================================
# CREATE CONTROLLED MYSQL DATA
# ============================================================

def create_mysql_data():

    connection = get_mysql_connection()
    cursor = connection.cursor()

    user_ids = []
    post_ids = []
    comment_ids = []

    print("\nCreating controlled MySQL workload...")

    try:

        # ----------------------------------------------------
        # USERS
        # ----------------------------------------------------

        for i in range(USER_COUNT):

            cursor.execute(
                """
                INSERT INTO users (name, email)
                VALUES (%s, %s)
                """,
                (
                    f"ControlledUser_{RUN_ID}_{i}",
                    f"controlled_{RUN_ID}_{i}@benchmark.com"
                )
            )

            user_ids.append(cursor.lastrowid)

        connection.commit()

        # ----------------------------------------------------
        # POSTS
        # ----------------------------------------------------

        for i in range(POST_COUNT):

            user_id = user_ids[i % len(user_ids)]

            cursor.execute(
                """
                INSERT INTO posts
                (user_id, post_type, caption)
                VALUES (%s, %s, %s)
                """,
                (
                    user_id,
                    "text",
                    f"Controlled benchmark post {RUN_ID}_{i}"
                )
            )

            post_ids.append(cursor.lastrowid)

        connection.commit()

        # ----------------------------------------------------
        # FOLLOWS
        # ----------------------------------------------------

        for i in range(FOLLOW_COUNT):

            follower = user_ids[i % len(user_ids)]
            following = user_ids[(i + 1) % len(user_ids)]

            if follower == following:
                following = user_ids[(i + 2) % len(user_ids)]

            try:
                cursor.execute(
                    """
                    INSERT INTO follows
                    (follower_id, following_id)
                    VALUES (%s, %s)
                    """,
                    (follower, following)
                )
            except mysql.connector.Error:
                pass

        connection.commit()

        # ----------------------------------------------------
        # LIKES
        # ----------------------------------------------------

        for i in range(LIKE_COUNT):

            cursor.execute(
                """
                INSERT INTO likes
                (user_id, post_id)
                VALUES (%s, %s)
                """,
                (
                    user_ids[i % len(user_ids)],
                    post_ids[i % len(post_ids)]
                )
            )

        connection.commit()

        # ----------------------------------------------------
        # COMMENTS
        # ----------------------------------------------------

        for i in range(COMMENT_COUNT):

            cursor.execute(
                """
                INSERT INTO comments
                (user_id, post_id, comment_text)
                VALUES (%s, %s, %s)
                """,
                (
                    user_ids[i % len(user_ids)],
                    post_ids[i % len(post_ids)],
                    f"Controlled comment {RUN_ID}_{i}"
                )
            )

            comment_ids.append(cursor.lastrowid)

        connection.commit()

        # ----------------------------------------------------
        # REPLIES
        # ----------------------------------------------------

        for i in range(REPLY_COUNT):

            cursor.execute(
                """
                INSERT INTO comment_replies
                (comment_id, user_id, reply_text)
                VALUES (%s, %s, %s)
                """,
                (
                    comment_ids[i % len(comment_ids)],
                    user_ids[i % len(user_ids)],
                    f"Controlled reply {RUN_ID}_{i}"
                )
            )

        connection.commit()

        # ----------------------------------------------------
        # SHARES
        # ----------------------------------------------------

        for i in range(SHARE_COUNT):

            cursor.execute(
                """
                INSERT INTO shares
                (user_id, post_id)
                VALUES (%s, %s)
                """,
                (
                    user_ids[i % len(user_ids)],
                    post_ids[i % len(post_ids)]
                )
            )

        connection.commit()

        # ----------------------------------------------------
        # VIEWS
        # ----------------------------------------------------

        for i in range(VIEW_COUNT):

            cursor.execute(
                """
                INSERT INTO views
                (user_id, post_id)
                VALUES (%s, %s)
                """,
                (
                    user_ids[i % len(user_ids)],
                    post_ids[i % len(post_ids)]
                )
            )

        connection.commit()

        print("MySQL controlled data created successfully.")

        return {
            "users": user_ids,
            "posts": post_ids,
            "comments": comment_ids
        }

    finally:

        cursor.close()
        connection.close()


# ============================================================
# CREATE CONTROLLED MONGODB DATA
# ============================================================

def create_mongo_data():

    print("Creating controlled MongoDB workload...")

    users = []
    posts = []
    comments = []

    # --------------------------------------------------------
    # USERS
    # --------------------------------------------------------

    for i in range(USER_COUNT):

        result = mongo_db.users.insert_one({
            "name": f"ControlledUser_{RUN_ID}_{i}",
            "email": f"controlled_{RUN_ID}_{i}@benchmark.com",
            "benchmark_run": RUN_ID
        })

        users.append(str(result.inserted_id))

    # --------------------------------------------------------
    # POSTS
    # --------------------------------------------------------

    for i in range(POST_COUNT):

        result = mongo_db.posts.insert_one({
            "user_id": users[i % len(users)],
            "post_type": "text",
            "caption": f"Controlled benchmark post {RUN_ID}_{i}",
            "benchmark_run": RUN_ID
        })

        posts.append(str(result.inserted_id))

    # --------------------------------------------------------
    # FOLLOWS
    # --------------------------------------------------------

    follow_pairs = set()

    for i in range(FOLLOW_COUNT):

        follower = users[i % len(users)]
        following = users[(i + 1) % len(users)]

        if follower == following:
            following = users[(i + 2) % len(users)]

        pair = (follower, following)

        if pair not in follow_pairs:

            mongo_db.follows.insert_one({
                "follower_id": follower,
                "following_id": following,
                "benchmark_run": RUN_ID
            })

            follow_pairs.add(pair)

    # --------------------------------------------------------
    # LIKES
    # --------------------------------------------------------

    for i in range(LIKE_COUNT):

        mongo_db.likes.insert_one({
            "user_id": users[i % len(users)],
            "post_id": posts[i % len(posts)],
            "benchmark_run": RUN_ID
        })

    # --------------------------------------------------------
    # COMMENTS
    # --------------------------------------------------------

    for i in range(COMMENT_COUNT):

        result = mongo_db.comments.insert_one({
            "user_id": users[i % len(users)],
            "post_id": posts[i % len(posts)],
            "comment_text": f"Controlled comment {RUN_ID}_{i}",
            "benchmark_run": RUN_ID
        })

        comments.append(str(result.inserted_id))

    # --------------------------------------------------------
    # REPLIES
    # --------------------------------------------------------

    for i in range(REPLY_COUNT):

        mongo_db.comment_replies.insert_one({
            "comment_id": comments[i % len(comments)],
            "user_id": users[i % len(users)],
            "reply_text": f"Controlled reply {RUN_ID}_{i}",
            "benchmark_run": RUN_ID
        })

    # --------------------------------------------------------
    # SHARES
    # --------------------------------------------------------

    for i in range(SHARE_COUNT):

        mongo_db.shares.insert_one({
            "user_id": users[i % len(users)],
            "post_id": posts[i % len(posts)],
            "benchmark_run": RUN_ID
        })

    # --------------------------------------------------------
    # VIEWS
    # --------------------------------------------------------

    for i in range(VIEW_COUNT):

        mongo_db.views.insert_one({
            "user_id": users[i % len(users)],
            "post_id": posts[i % len(posts)],
            "benchmark_run": RUN_ID
        })

    print("MongoDB controlled data created successfully.")

    return {
        "users": users,
        "posts": posts,
        "comments": comments
    }


# ============================================================
# MYSQL INSERT TEST
# ============================================================

def mysql_insert_test():

    connection = get_mysql_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for i in range(USER_COUNT):

        cursor.execute(
            """
            INSERT INTO users (name, email)
            VALUES (%s, %s)
            """,
            (
                f"InsertTest_{RUN_ID}_{i}",
                f"insert_test_{RUN_ID}_{i}@benchmark.com"
            )
        )

    connection.commit()

    end = time.perf_counter()

    # Delete temporary insert-test users
    cursor.execute(
        """
        DELETE FROM users
        WHERE email LIKE %s
        """,
        (f"insert_test_{RUN_ID}_%@benchmark.com",)
    )

    connection.commit()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# MONGODB INSERT TEST
# ============================================================

def mongo_insert_test():

    documents = []

    for i in range(USER_COUNT):

        documents.append({
            "name": f"InsertTest_{RUN_ID}_{i}",
            "email": f"insert_test_{RUN_ID}_{i}@benchmark.com"
        })

    start = time.perf_counter()

    mongo_db.users.insert_many(documents)

    end = time.perf_counter()

    mongo_db.users.delete_many({
        "email": {
            "$regex": f"^insert_test_{RUN_ID}_"
        }
    })

    return end - start


# ============================================================
# MYSQL READ TEST
# ============================================================

def mysql_read_test(post_ids):

    connection = get_mysql_connection()
    cursor = connection.cursor()

    placeholders = ",".join(["%s"] * len(post_ids))

    query = f"""
        SELECT
            post_id,
            user_id,
            post_type,
            caption,
            created_at
        FROM posts
        WHERE post_id IN ({placeholders})
        ORDER BY created_at DESC
    """

    start = time.perf_counter()

    for _ in range(REPEATS):

        cursor.execute(query, tuple(post_ids))
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# MONGODB READ TEST
# ============================================================

def mongo_read_test():

    start = time.perf_counter()

    for _ in range(REPEATS):

        list(
            mongo_db.posts.find(
                {"benchmark_run": RUN_ID}
            ).sort("_id", -1)
        )

    end = time.perf_counter()

    return end - start


# ============================================================
# MYSQL FEED TEST
# ============================================================

def mysql_feed_test(user_id):

    connection = get_mysql_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for _ in range(REPEATS):

        cursor.execute(
            """
            SELECT
                posts.post_id,
                posts.user_id,
                users.name,
                posts.post_type,
                posts.caption,
                posts.created_at

            FROM posts

            JOIN users
                ON posts.user_id = users.user_id

            JOIN follows
                ON posts.user_id = follows.following_id

            WHERE follows.follower_id = %s

            AND posts.post_id IN (
                SELECT post_id
                FROM posts
                WHERE post_id IN (
                    SELECT post_id
                    FROM posts
                    WHERE post_id IS NOT NULL
                )
            )

            ORDER BY posts.created_at DESC
            """,
            (user_id,)
        )

        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# MONGODB FEED TEST
# ============================================================

def mongo_feed_test(user_id):

    start = time.perf_counter()

    for _ in range(REPEATS):

        following = list(
            mongo_db.follows.find(
                {
                    "follower_id": user_id,
                    "benchmark_run": RUN_ID
                },
                {
                    "_id": 0,
                    "following_id": 1
                }
            )
        )

        following_ids = [
            item["following_id"]
            for item in following
        ]

        list(
            mongo_db.posts.find(
                {
                    "user_id": {
                        "$in": following_ids
                    },
                    "benchmark_run": RUN_ID
                }
            ).sort("_id", -1)
        )

    end = time.perf_counter()

    return end - start


# ============================================================
# MYSQL ACTIVITY AGGREGATION TEST
# ============================================================

def mysql_activity_test(post_ids):

    connection = get_mysql_connection()
    cursor = connection.cursor()

    placeholders = ",".join(["%s"] * len(post_ids))

    query = f"""
        SELECT
            p.post_id,
            p.caption,
            COUNT(DISTINCT l.like_id) AS likes,
            COUNT(DISTINCT c.comment_id) AS comments,
            COUNT(DISTINCT s.share_id) AS shares,
            COUNT(DISTINCT v.view_id) AS views

        FROM posts p

        LEFT JOIN likes l
            ON p.post_id = l.post_id

        LEFT JOIN comments c
            ON p.post_id = c.post_id

        LEFT JOIN shares s
            ON p.post_id = s.post_id

        LEFT JOIN views v
            ON p.post_id = v.post_id

        WHERE p.post_id IN ({placeholders})

        GROUP BY
            p.post_id,
            p.caption

        ORDER BY p.post_id
    """

    start = time.perf_counter()

    for _ in range(REPEATS):

        cursor.execute(query, tuple(post_ids))
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# MONGODB ACTIVITY AGGREGATION TEST
# ============================================================

def mongo_activity_test():

    start = time.perf_counter()

    for _ in range(REPEATS):

        list(
            mongo_db.posts.aggregate([
                {
                    "$match": {
                        "benchmark_run": RUN_ID
                    }
                },
                {
                    "$lookup": {
                        "from": "likes",
                        "let": {
                            "post_id": {
                                "$toString": "$_id"
                            }
                        },
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$eq": [
                                            "$post_id",
                                            "$$post_id"
                                        ]
                                    }
                                }
                            }
                        ],
                        "as": "likes"
                    }
                },
                {
                    "$lookup": {
                        "from": "comments",
                        "let": {
                            "post_id": {
                                "$toString": "$_id"
                            }
                        },
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$eq": [
                                            "$post_id",
                                            "$$post_id"
                                        ]
                                    }
                                }
                            }
                        ],
                        "as": "comments"
                    }
                },
                {
                    "$lookup": {
                        "from": "shares",
                        "let": {
                            "post_id": {
                                "$toString": "$_id"
                            }
                        },
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$eq": [
                                            "$post_id",
                                            "$$post_id"
                                        ]
                                    }
                                }
                            }
                        ],
                        "as": "shares"
                    }
                },
                {
                    "$lookup": {
                        "from": "views",
                        "let": {
                            "post_id": {
                                "$toString": "$_id"
                            }
                        },
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$eq": [
                                            "$post_id",
                                            "$$post_id"
                                        ]
                                    }
                                }
                            }
                        ],
                        "as": "views"
                    }
                },
                {
                    "$project": {
                        "_id": 1,
                        "caption": 1,
                        "likes": {
                            "$size": "$likes"
                        },
                        "comments": {
                            "$size": "$comments"
                        },
                        "shares": {
                            "$size": "$shares"
                        },
                        "views": {
                            "$size": "$views"
                        }
                    }
                }
            ])
        )

    end = time.perf_counter()

    return end - start


# ============================================================
# MYSQL NESTED COMMENTS TEST
# ============================================================

def mysql_nested_comments_test():

    connection = get_mysql_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for _ in range(REPEATS):

        cursor.execute(
            """
            SELECT
                c.comment_id,
                c.post_id,
                c.user_id AS comment_user_id,
                c.comment_text,
                r.reply_id,
                r.user_id AS reply_user_id,
                r.reply_text

            FROM comments c

            LEFT JOIN comment_replies r
                ON r.comment_id = c.comment_id

            WHERE c.comment_text LIKE %s

            ORDER BY
                c.comment_id,
                r.reply_id
            """,
            (f"Controlled comment {RUN_ID}_%",)
        )

        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# MONGODB NESTED COMMENTS TEST
# ============================================================

def mongo_nested_comments_test():

    start = time.perf_counter()

    for _ in range(REPEATS):

        list(
            mongo_db.comments.aggregate([
                {
                    "$match": {
                        "benchmark_run": RUN_ID
                    }
                },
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
                        "comment_text": 1,
                        "replies": 1
                    }
                }
            ])
        )

    end = time.perf_counter()

    return end - start


# ============================================================
# CLEANUP MYSQL
# ============================================================

def cleanup_mysql(data):

    connection = get_mysql_connection()
    cursor = connection.cursor()

    try:

        print("\nCleaning temporary MySQL data...")

        # Replies
        if data["comments"]:

            placeholders = ",".join(
                ["%s"] * len(data["comments"])
            )

            cursor.execute(
                f"""
                DELETE FROM comment_replies
                WHERE comment_id IN ({placeholders})
                """,
                tuple(data["comments"])
            )

        # Comments
        if data["comments"]:

            placeholders = ",".join(
                ["%s"] * len(data["comments"])
            )

            cursor.execute(
                f"""
                DELETE FROM comments
                WHERE comment_id IN ({placeholders})
                """,
                tuple(data["comments"])
            )

        # Activity
        if data["posts"]:

            placeholders = ",".join(
                ["%s"] * len(data["posts"])
            )

            cursor.execute(
                f"""
                DELETE FROM likes
                WHERE post_id IN ({placeholders})
                """,
                tuple(data["posts"])
            )

            cursor.execute(
                f"""
                DELETE FROM shares
                WHERE post_id IN ({placeholders})
                """,
                tuple(data["posts"])
            )

            cursor.execute(
                f"""
                DELETE FROM views
                WHERE post_id IN ({placeholders})
                """,
                tuple(data["posts"])
            )

        # Follows
        if data["users"]:

            placeholders = ",".join(
                ["%s"] * len(data["users"])
            )

            cursor.execute(
                f"""
                DELETE FROM follows
                WHERE follower_id IN ({placeholders})
                AND following_id IN ({placeholders})
                """,
                tuple(data["users"]) + tuple(data["users"])
            )

        # Posts
        if data["posts"]:

            placeholders = ",".join(
                ["%s"] * len(data["posts"])
            )

            cursor.execute(
                f"""
                DELETE FROM posts
                WHERE post_id IN ({placeholders})
                """,
                tuple(data["posts"])
            )

        # Users
        if data["users"]:

            placeholders = ",".join(
                ["%s"] * len(data["users"])
            )

            cursor.execute(
                f"""
                DELETE FROM users
                WHERE user_id IN ({placeholders})
                """,
                tuple(data["users"])
            )

        connection.commit()

        print("Temporary MySQL data removed.")

    finally:

        cursor.close()
        connection.close()


# ============================================================
# CLEANUP MONGODB
# ============================================================

def cleanup_mongo():

    print("Cleaning temporary MongoDB data...")

    mongo_db.comment_replies.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.comments.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.likes.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.shares.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.views.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.follows.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.posts.delete_many({
        "benchmark_run": RUN_ID
    })

    mongo_db.users.delete_many({
        "benchmark_run": RUN_ID
    })

    print("Temporary MongoDB data removed.")


# ============================================================
# SAVE RESULTS
# ============================================================

def save_results(results):

    os.makedirs("benchmark", exist_ok=True)

    with open(
        "benchmark/controlled_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Database",
            "Test",
            "Time_Seconds"
        ])

        for database, tests in results.items():

            for test_name, value in tests.items():

                writer.writerow([
                    database,
                    test_name,
                    value
                ])

    with open(
        "benchmark/controlled_workload.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Data_Type",
            "Workload_Size"
        ])

        writer.writerow(["Users", USER_COUNT])
        writer.writerow(["Posts", POST_COUNT])
        writer.writerow(["Follows", FOLLOW_COUNT])
        writer.writerow(["Likes", LIKE_COUNT])
        writer.writerow(["Comments", COMMENT_COUNT])
        writer.writerow(["Comment Replies", REPLY_COUNT])
        writer.writerow(["Shares", SHARE_COUNT])
        writer.writerow(["Views", VIEW_COUNT])

    print("\nResults saved to:")
    print("benchmark/controlled_results.csv")
    print("benchmark/controlled_workload.csv")


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 60)
    print("          CONTROLLED MYSQL VS MONGODB")
    print("=" * 60)

    print()
    print("Same workload will be created in BOTH databases.")
    print()
    print(f"Users            : {USER_COUNT}")
    print(f"Posts            : {POST_COUNT}")
    print(f"Follows          : {FOLLOW_COUNT}")
    print(f"Likes            : {LIKE_COUNT}")
    print(f"Comments         : {COMMENT_COUNT}")
    print(f"Replies          : {REPLY_COUNT}")
    print(f"Shares           : {SHARE_COUNT}")
    print(f"Views            : {VIEW_COUNT}")
    print(f"Test repetitions : {REPEATS}")

    mysql_data = None

    try:

        # ----------------------------------------------------
        # CREATE SAME CONTROLLED WORKLOAD
        # ----------------------------------------------------

        mysql_data = create_mysql_data()
        mongo_data = create_mongo_data()

        mysql_feed_user = mysql_data["users"][0]
        mongo_feed_user = mongo_data["users"][0]

        print()
        print("=" * 60)
        print("RUNNING CONTROLLED BENCHMARKS")
        print("=" * 60)

        # ----------------------------------------------------
        # MYSQL
        # ----------------------------------------------------

        print("\nMYSQL")

        print("Running Insert test...")
        mysql_insert = mysql_insert_test()

        print("Running Read test...")
        mysql_read = mysql_read_test(
            mysql_data["posts"]
        )

        print("Running Feed test...")
        mysql_feed = mysql_feed_test(
            mysql_feed_user
        )

        print("Running Activity Aggregation test...")
        mysql_activity = mysql_activity_test(
            mysql_data["posts"]
        )

        print("Running Nested Comments test...")
        mysql_nested = mysql_nested_comments_test()

        # ----------------------------------------------------
        # MONGODB
        # ----------------------------------------------------

        print("\nMONGODB")

        print("Running Insert test...")
        mongo_insert = mongo_insert_test()

        print("Running Read test...")
        mongo_read = mongo_read_test()

        print("Running Feed test...")
        mongo_feed = mongo_feed_test(
            mongo_feed_user
        )

        print("Running Activity Aggregation test...")
        mongo_activity = mongo_activity_test()

        print("Running Nested Comments test...")
        mongo_nested = mongo_nested_comments_test()

        # ----------------------------------------------------
        # RESULTS
        # ----------------------------------------------------

        results = {

            "MySQL": {
                "Insert": mysql_insert,
                "Read": mysql_read,
                "Feed": mysql_feed,
                "Activity Aggregation": mysql_activity,
                "Nested Comments": mysql_nested
            },

            "MongoDB": {
                "Insert": mongo_insert,
                "Read": mongo_read,
                "Feed": mongo_feed,
                "Activity Aggregation": mongo_activity,
                "Nested Comments": mongo_nested
            }
        }

        print()
        print("=" * 60)
        print("          CONTROLLED BENCHMARK RESULTS")
        print("=" * 60)

        print()

        for test in [
            "Insert",
            "Read",
            "Feed",
            "Activity Aggregation",
            "Nested Comments"
        ]:

            print(f"{test}")
            print(
                f"  MySQL   : "
                f"{results['MySQL'][test]:.6f} seconds"
            )
            print(
                f"  MongoDB : "
                f"{results['MongoDB'][test]:.6f} seconds"
            )
            print()

        save_results(results)

    finally:

        # Always remove temporary controlled data
        if mysql_data is not None:
            cleanup_mysql(mysql_data)

        cleanup_mongo()

        mongo_client.close()

    print("=" * 60)
    print("CONTROLLED BENCHMARK COMPLETED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    main()