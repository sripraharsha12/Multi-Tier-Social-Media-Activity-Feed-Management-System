import time
import csv
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# MYSQL CONNECTION
# ============================================================

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        port=int(os.getenv("MYSQL_PORT"))
    )


# ============================================================
# CURRENT DATA COUNTS
# ============================================================

def get_counts():
    connection = get_connection()
    cursor = connection.cursor()

    tables = [
        "users",
        "posts",
        "follows",
        "likes",
        "comments",
        "comment_replies",
        "shares",
        "views"
    ]

    counts = {}

    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        counts[table] = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return counts


# ============================================================
# TEST 1: INSERT PERFORMANCE
# Uses a batch size derived from the CURRENT data size.
# ============================================================

def test_insert(batch_size):
    connection = get_connection()
    cursor = connection.cursor()

    timestamp = int(time.time())

    start = time.perf_counter()

    for i in range(batch_size):
        cursor.execute(
            """
            INSERT INTO users (name, email)
            VALUES (%s, %s)
            """,
            (
                f"BenchmarkUser_{timestamp}_{i}",
                f"benchmark_{timestamp}_{i}@test.com"
            )
        )

    connection.commit()
    end = time.perf_counter()

    # Remove only the temporary benchmark users.
    cursor.execute(
        """
        DELETE FROM users
        WHERE email LIKE %s
        """,
        (f"benchmark_{timestamp}_%@test.com",)
    )
    connection.commit()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# TEST 2: READ PERFORMANCE
# Reads the ACTUAL current posts.
# ============================================================

def test_read():
    connection = get_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for _ in range(10):
        cursor.execute(
            """
            SELECT post_id, user_id, post_type, caption, created_at
            FROM posts
            ORDER BY created_at DESC
            """
        )
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# TEST 3: DYNAMIC FEED PERFORMANCE
# Uses the ACTUAL current users, follows and posts.
# ============================================================

def test_feed():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT follower_id
        FROM follows
        LIMIT 1
        """
    )
    row = cursor.fetchone()

    if not row:
        cursor.close()
        connection.close()
        return 0.0

    follower_id = row[0]

    start = time.perf_counter()

    for _ in range(10):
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
            ORDER BY posts.created_at DESC
            """,
            (follower_id,)
        )
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# TEST 4: ACTIVITY AGGREGATION
# Uses the ACTUAL current activity data.
# ============================================================

def test_activity():
    connection = get_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for _ in range(10):
        cursor.execute(
            """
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
            GROUP BY p.post_id, p.caption
            ORDER BY p.post_id
            """
        )
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# TEST 5: NESTED COMMENTS + REPLIES
#
# Logical workload:
# Post -> Comments -> Replies
#
# This reads the ACTUAL current comments and replies.
# ============================================================

def test_nested_comments():
    connection = get_connection()
    cursor = connection.cursor()

    start = time.perf_counter()

    for _ in range(10):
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
            ORDER BY c.comment_id, r.reply_id
            """
        )
        cursor.fetchall()

    end = time.perf_counter()

    cursor.close()
    connection.close()

    return end - start


# ============================================================
# RUN BENCHMARK
# ============================================================

print("\n==============================================")
print("             MYSQL BENCHMARK")
print("==============================================\n")

before = get_counts()

print("CURRENT MYSQL DATA")
for key, value in before.items():
    print(f"{key:16}: {value}")

# Use the smaller current user count so the temporary insert
# workload is comparable with MongoDB.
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
    "benchmark/mysql_results.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "Database",
        "Test",
        "Time_Seconds"
    ])

    writer.writerow(["MySQL", "Insert", insert_time])
    writer.writerow(["MySQL", "Read", read_time])
    writer.writerow(["MySQL", "Feed", feed_time])
    writer.writerow([
        "MySQL",
        "Activity Aggregation",
        activity_time
    ])
    writer.writerow([
        "MySQL",
        "Nested Comments",
        nested_comments_time
    ])


# Save the data-size snapshot used for this run.
with open(
    "benchmark/mysql_data_counts.csv",
    "w",
    newline=""
) as file:

    writer = csv.writer(file)
    writer.writerow(["Database", "Data_Type", "Count"])

    for key, value in before.items():
        writer.writerow(["MySQL", key, value])


print("\nResults saved to:")
print("benchmark/mysql_results.csv")
print("benchmark/mysql_data_counts.csv")

print("\nMySQL benchmark completed successfully.")
