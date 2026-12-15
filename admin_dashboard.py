import time

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import mysql.connector
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Admin Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Social Media Admin Dashboard")
st.caption("Internal analytics and MySQL vs MongoDB comparison")

# =========================================================
# DATABASE CONNECTIONS
# =========================================================

MYSQL_TABLES = [
    "users", "posts", "follows", "likes",
    "comments", "comment_replies", "shares", "views"
]

MONGO_COLLECTIONS = [
    "users", "posts", "follows", "likes",
    "comments", "comment_replies", "shares", "views"
]


def get_mysql_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        port=int(os.getenv("MYSQL_PORT"))
    )


@st.cache_resource
def get_mongo_client():
    return MongoClient("mongodb://localhost:27017")


mongo_client = get_mongo_client()
mongo_db = mongo_client["socialmedia_db"]


# =========================================================
# SHARED HELPERS
# =========================================================

def run_mysql_query(query, params=None):
    """Run a MySQL query, returning (rows_as_dicts, error_string_or_None)."""
    try:
        conn = get_mysql_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        return rows, None
    except Exception as e:
        return [], str(e)


def get_mysql_count(table):
    rows, err = run_mysql_query(f"SELECT COUNT(*) AS cnt FROM {table}")
    if err:
        return 0, err
    return (rows[0]["cnt"] if rows else 0), None


def get_mongo_count(collection):
    try:
        if collection not in mongo_db.list_collection_names():
            return 0, "collection does not exist"
        return mongo_db[collection].estimated_document_count(), None
    except Exception as e:
        return 0, str(e)


def get_mongo_sample(collection, filter_=None, limit=1):
    try:
        if collection not in mongo_db.list_collection_names():
            return [], "collection does not exist"
        docs = list(mongo_db[collection].find(filter_ or {}).limit(limit))
        for d in docs:
            d["_id"] = str(d.get("_id", ""))
        return docs, None
    except Exception as e:
        return [], str(e)


def safe_metric(col, label, value, err=None):
    if err:
        col.metric(label, "—")
    else:
        col.metric(label, value)


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("Admin Panel")

page = st.sidebar.radio(
    "Select Section",
    [
        "Overview",
        "Data Modeling",
        "Dynamic Feed",
        "Nested Comments",
        "Social Activity",
        "Users & Posts",
        "Database Performance",
        "Scalability",
        "Comparison Summary",
    ]
)


# =========================================================
# OVERVIEW
# =========================================================

if page == "Overview":

    st.header("📌 System Overview")
    st.info(
        "The counts below reflect **current application records** in each "
        "database right now. They are separate from the controlled "
        "performance benchmarks shown under **Database Performance** — "
        "those come from `benchmark/*.csv` and measure query speed, not "
        "how much data currently exists."
    )

    st.subheader("MySQL — Current Application Records")
    m_cols = st.columns(4)
    m_cols2 = st.columns(4)
    mysql_counts = {}
    mysql_errors = {}
    for i, table in enumerate(MYSQL_TABLES):
        count, err = get_mysql_count(table)
        mysql_counts[table] = count
        mysql_errors[table] = err
        target_col = m_cols[i] if i < 4 else m_cols2[i - 4]
        safe_metric(target_col, table.replace("_", " ").title(), count, err)

    if any(mysql_errors.values()):
        with st.expander("MySQL errors"):
            for t, e in mysql_errors.items():
                if e:
                    st.warning(f"`{t}`: {e}")

    st.subheader("MongoDB — Current Application Records")
    g_cols = st.columns(4)
    g_cols2 = st.columns(4)
    mongo_counts = {}
    mongo_errors = {}
    for i, coll in enumerate(MONGO_COLLECTIONS):
        count, err = get_mongo_count(coll)
        mongo_counts[coll] = count
        mongo_errors[coll] = err
        target_col = g_cols[i] if i < 4 else g_cols2[i - 4]
        safe_metric(target_col, coll.replace("_", " ").title(), count, err)

    if any(mongo_errors.values()):
        with st.expander("MongoDB errors / missing collections"):
            for c, e in mongo_errors.items():
                if e:
                    st.warning(f"`{c}`: {e}")

    if sum(mysql_counts.values()) == 0 and sum(mongo_counts.values()) == 0:
        st.warning(
            "Both databases currently show 0 records for these tables/"
            "collections. Run `backend/seed_data.py` (or use the app) to "
            "populate data before exploring the experiment sections below."
        )


# =========================================================
# DATA MODELING
# =========================================================

elif page == "Data Modeling":

    st.header("🧬 Data Modeling — MySQL vs MongoDB")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("MySQL — Relational Model")
        st.write(
            "MySQL represents relationships using **tables, primary keys, "
            "foreign keys, and joins**. Each entity is normalized into its "
            "own table."
        )
        for table in MYSQL_TABLES:
            with st.expander(f"`{table}` schema"):
                rows, err = run_mysql_query(f"DESCRIBE {table}")
                if err:
                    st.warning(f"Could not read schema: {err}")
                elif rows:
                    st.dataframe(
                        pd.DataFrame(rows),
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No schema info returned.")

    with col2:
        st.subheader("MongoDB — Document Model")
        st.write(
            "MongoDB represents data using **documents**, which may embed "
            "related data (e.g. nested arrays) or reference it across "
            "separate collections, depending on how each collection was "
            "designed. The structures below are inferred from an actual "
            "sample document currently stored in each collection — nothing "
            "here is assumed or hardcoded."
        )
        for coll in MONGO_COLLECTIONS:
            with st.expander(f"`{coll}` sample document"):
                docs, err = get_mongo_sample(coll, limit=1)
                if err:
                    st.warning(f"Could not read collection: {err}")
                elif docs:
                    st.json(docs[0])
                else:
                    st.info("Collection exists but has no documents yet.")

    st.markdown("---")
    st.caption(
        "Neither model is shown as superior here — this section only "
        "documents how each database currently represents the same "
        "logical entities."
    )


# =========================================================
# DYNAMIC FEED EXPERIMENT
# =========================================================

elif page == "Dynamic Feed":

    st.header("🧭 Dynamic Feed Experiment")
    st.caption(
        "Logical operation: user → people they follow → posts from those "
        "people → sorted by creation time. Run against real data in both "
        "databases for the SAME selected user."
    )

    users, err = run_mysql_query(
        "SELECT user_id, name FROM users ORDER BY user_id"
    )

    if err:
        st.error(f"Could not load users from MySQL: {err}")
    elif not users:
        st.warning(
            "No application data available. Create users, follows and "
            "posts to run this experiment."
        )
    else:
        user_labels = {u["user_id"]: f'{u["name"]} (id {u["user_id"]})' for u in users}
        selected_id = st.selectbox(
            "Select a user",
            options=list(user_labels.keys()),
            format_func=lambda uid: user_labels[uid]
        )

        st.caption(
            "Note: this assumes the same user_id exists in both databases "
            "(i.e. both were seeded from the same source data)."
        )

        col_mysql, col_mongo = st.columns(2)

        # ---------------- MySQL ----------------
        with col_mysql:
            st.subheader("MySQL")

            following, err_f = run_mysql_query(
                """
                SELECT u.user_id, u.name
                FROM follows f
                JOIN users u ON f.following_id = u.user_id
                WHERE f.follower_id = %s
                """,
                (selected_id,)
            )

            if err_f:
                st.error(err_f)
            else:
                st.write(f"**Following:** {len(following)} user(s)")
                if following:
                    st.dataframe(
                        pd.DataFrame(following),
                        use_container_width=True,
                        hide_index=True
                    )

            feed, err_feed = run_mysql_query(
                """
                SELECT p.post_id, u.name AS author, p.post_type,
                       p.caption, p.created_at
                FROM posts p
                JOIN follows f ON p.user_id = f.following_id
                JOIN users u ON p.user_id = u.user_id
                WHERE f.follower_id = %s
                ORDER BY p.created_at DESC
                """,
                (selected_id,)
            )

            if err_feed:
                st.error(err_feed)
            elif feed:
                st.write(f"**Feed posts:** {len(feed)}")
                st.dataframe(
                    pd.DataFrame(feed),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info("No feed posts for this user yet.")

        # ---------------- MongoDB ----------------
        with col_mongo:
            st.subheader("MongoDB")

            try:
                mongo_following = list(
                    mongo_db.follows.find({"follower_id": selected_id})
                )
                following_ids = [
                    f.get("following_id") for f in mongo_following
                ]

                following_docs = list(
                    mongo_db.users.find({"user_id": {"$in": following_ids}})
                ) if following_ids else []

                st.write(f"**Following:** {len(following_docs)} user(s)")
                if following_docs:
                    st.dataframe(
                        pd.DataFrame(
                            [{"user_id": d.get("user_id"), "name": d.get("name")}
                             for d in following_docs]
                        ),
                        use_container_width=True,
                        hide_index=True
                    )

                if following_ids:
                    mongo_feed = list(
                        mongo_db.posts.find(
                            {"user_id": {"$in": following_ids}}
                        ).sort("created_at", -1)
                    )
                else:
                    mongo_feed = []

                if mongo_feed:
                    author_map = {
                        d.get("user_id"): d.get("name")
                        for d in following_docs
                    }
                    feed_rows = [
                        {
                            "post_id": p.get("post_id"),
                            "author": author_map.get(p.get("user_id")),
                            "post_type": p.get("post_type"),
                            "caption": p.get("caption"),
                            "created_at": p.get("created_at"),
                        }
                        for p in mongo_feed
                    ]
                    st.write(f"**Feed posts:** {len(feed_rows)}")
                    st.dataframe(
                        pd.DataFrame(feed_rows),
                        use_container_width=True,
                        hide_index=True
                    )
                else:
                    st.info("No feed posts for this user yet.")

            except Exception as e:
                st.error(f"MongoDB error: {e}")

        st.markdown("---")
        st.write(
            "**Implementation difference:** MySQL builds this feed with a "
            "relational join across `posts`, `follows`, and `users`. "
            "MongoDB performs the equivalent logical operation with "
            "separate queries (`follows.find` → `posts.find($in)`), since "
            "these collections are not embedded into a single document "
            "here."
        )


# =========================================================
# NESTED COMMENTS EXPERIMENT
# =========================================================

elif page == "Nested Comments":

    st.header("🧵 Nested Comments Experiment")
    st.caption("Post → Comment → Reply, shown from real data in both databases.")

    posts, err = run_mysql_query(
        "SELECT post_id, caption FROM posts ORDER BY post_id"
    )

    if err:
        st.error(f"Could not load posts from MySQL: {err}")
    elif not posts:
        st.warning(
            "No application data available. Create posts and comments to "
            "run this experiment."
        )
    else:
        post_labels = {
            p["post_id"]: f'#{p["post_id"]} — {(p["caption"] or "")[:40]}'
            for p in posts
        }
        selected_post_id = st.selectbox(
            "Select a post",
            options=list(post_labels.keys()),
            format_func=lambda pid: post_labels[pid]
        )

        col_mysql, col_mongo = st.columns(2)

        # ---------------- MySQL ----------------
        with col_mysql:
            st.subheader("MySQL")
            st.caption("Relational — via `comments` and `comment_replies` tables.")

            comments, err_c = run_mysql_query(
                """
                SELECT c.comment_id, c.comment_text, u.name AS author
                FROM comments c
                JOIN users u ON c.user_id = u.user_id
                WHERE c.post_id = %s
                ORDER BY c.created_at
                """,
                (selected_post_id,)
            )

            if err_c:
                st.error(err_c)
            elif not comments:
                st.info("No comments on this post yet.")
            else:
                for c in comments:
                    st.markdown(f"💬 **{c['author']}:** {c['comment_text']}")
                    replies, err_r = run_mysql_query(
                        """
                        SELECT r.reply_text, u.name AS author
                        FROM comment_replies r
                        JOIN users u ON r.user_id = u.user_id
                        WHERE r.comment_id = %s
                        ORDER BY r.created_at
                        """,
                        (c["comment_id"],)
                    )
                    if err_r:
                        st.warning(err_r)
                    for r in replies:
                        st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;↳ **{r['author']}:** {r['reply_text']}")

        # ---------------- MongoDB ----------------
        with col_mongo:
            st.subheader("MongoDB")

            try:
                post_doc = mongo_db.posts.find_one({"post_id": selected_post_id})
                embedded = bool(post_doc and "comments" in post_doc)

                if embedded:
                    st.caption("Embedded — comments/replies stored inside the post document.")
                    mongo_comments = post_doc.get("comments", [])
                else:
                    st.caption("Referenced — comments/replies stored in separate collections.")
                    mongo_comments = list(
                        mongo_db.comments.find({"post_id": selected_post_id})
                    )

                if not mongo_comments:
                    st.info("No comments on this post yet.")
                else:
                    for c in mongo_comments:
                        st.markdown(
                            f"💬 **{c.get('author', c.get('user_id'))}:** "
                            f"{c.get('comment_text', '')}"
                        )

                        if embedded:
                            replies = c.get("replies", [])
                        else:
                            replies = list(
                                mongo_db.comment_replies.find(
                                    {"comment_id": c.get("comment_id")}
                                )
                            )

                        for r in replies:
                            st.markdown(
                                f"&nbsp;&nbsp;&nbsp;&nbsp;↳ "
                                f"**{r.get('author', r.get('user_id'))}:** "
                                f"{r.get('reply_text', '')}"
                            )

            except Exception as e:
                st.error(f"MongoDB error: {e}")

        st.markdown("---")
        st.write(
            "**Note:** MySQL and MongoDB can both represent nested "
            "discussion structures, but they use different data-modeling "
            "approaches — MySQL through related tables and foreign keys, "
            "MongoDB through either embedded arrays or referenced "
            "collections, depending on how it was implemented."
        )


# =========================================================
# SOCIAL ACTIVITY
# =========================================================

elif page == "Social Activity":

    st.header("🔥 Social Activity — Current Application Data")
    st.caption("Not a performance measurement — this compares record counts only.")

    activity_tables = ["likes", "comments", "comment_replies", "shares", "views", "follows"]

    rows = []
    for t in activity_tables:
        mysql_c, mysql_e = get_mysql_count(t)
        mongo_c, mongo_e = get_mongo_count(t)
        rows.append({
            "Activity": t.replace("_", " ").title(),
            "MySQL": mysql_c if not mysql_e else None,
            "MongoDB": mongo_c if not mongo_e else None,
        })

    activity_df = pd.DataFrame(rows).set_index("Activity")

    st.dataframe(activity_df, use_container_width=True)

    chart_df = activity_df.dropna()
    if not chart_df.empty:
        st.bar_chart(chart_df)
    else:
        st.warning("No comparable activity data available in either database yet.")


# =========================================================
# USERS & POSTS
# =========================================================

elif page == "Users & Posts":

    st.header("👥📝 Users & Posts")

    tab_users, tab_posts = st.tabs(["Users", "Posts"])

    with tab_users:
        users, err = run_mysql_query(
            """
            SELECT user_id, name, email, created_at
            FROM users
            ORDER BY created_at DESC
            """
        )

        if err:
            st.error(f"User analytics error: {err}")
        elif not users:
            st.info("No users found.")
        else:
            users_df = pd.DataFrame(users)
            st.dataframe(users_df, use_container_width=True, hide_index=True)

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Users", len(users_df))

            users_df["created_at"] = pd.to_datetime(users_df["created_at"])
            col2.metric("Registration Days", users_df["created_at"].dt.date.nunique())
            col3.metric("Latest User", users_df.iloc[0]["name"])

    with tab_posts:
        posts, err = run_mysql_query(
            """
            SELECT post_id, user_id, post_type, caption, created_at
            FROM posts
            ORDER BY created_at DESC
            """
        )

        if err:
            st.error(f"Post analytics error: {err}")
        elif not posts:
            st.info("No posts found.")
        else:
            posts_df = pd.DataFrame(posts)
            st.dataframe(posts_df, use_container_width=True, hide_index=True)

            st.subheader("Post Type Distribution")
            type_counts = posts_df["post_type"].value_counts()

            if not type_counts.empty:
                col1, col2 = st.columns(2)
                with col1:
                    st.bar_chart(type_counts)
                with col2:
                    fig, ax = plt.subplots()
                    ax.pie(type_counts.values, labels=type_counts.index, autopct="%1.1f%%")
                    ax.set_title("Post Types")
                    st.pyplot(fig)


# =========================================================
# DATABASE PERFORMANCE (benchmark CSVs)
# =========================================================

elif page == "Database Performance":

    st.header("⚡ MySQL vs MongoDB — Live Benchmark")
    st.info(
        "This runs real queries against your databases **right now**, in "
        "the same four categories as the original benchmark study "
        "(Insert / Read / Feed / Activity Aggregation). It works even "
        "with an empty database — an empty table still has a real, "
        "measurable query time; it just won't be very interesting until "
        "you seed some data."
    )

    if st.button("▶️ Run live benchmark now"):

        REPS = 5
        live_rows = []

        # ---------------- INSERT ----------------
        ts = int(time.time() * 1000)

        try:
            conn = get_mysql_connection()
            cursor = conn.cursor()
            mysql_insert_times = []
            for i in range(REPS):
                start = time.perf_counter()
                cursor.execute(
                    "INSERT INTO users (name, email, password) "
                    "VALUES (%s, %s, %s)",
                    (f"_benchmark_test_{ts}_{i}",
                     f"_benchmark_{ts}_{i}@test.local",
                     "benchmark")
                )
                conn.commit()
                mysql_insert_times.append(time.perf_counter() - start)
                cursor.execute(
                    "DELETE FROM users WHERE email = %s",
                    (f"_benchmark_{ts}_{i}@test.local",)
                )
                conn.commit()
            cursor.close()
            conn.close()
            mysql_insert_avg = sum(mysql_insert_times) / REPS
            insert_err = None
        except Exception as e:
            mysql_insert_avg = None
            insert_err = str(e)

        try:
            mongo_insert_times = []
            for i in range(REPS):
                doc = {
                    "user_id": -(ts + i),  # unlikely to collide with real IDs
                    "name": f"_benchmark_test_{ts}_{i}",
                    "email": f"_benchmark_{ts}_{i}@test.local",
                }
                start = time.perf_counter()
                result = mongo_db.users.insert_one(doc)
                mongo_insert_times.append(time.perf_counter() - start)
                mongo_db.users.delete_one({"_id": result.inserted_id})
            mongo_insert_avg = sum(mongo_insert_times) / REPS
        except Exception as e:
            mongo_insert_avg = None
            if insert_err is None:
                insert_err = str(e)

        live_rows.append({
            "Test": "Insert",
            "Time_Seconds_MySQL": mysql_insert_avg,
            "Time_Seconds_MongoDB": mongo_insert_avg,
        })

        # ---------------- READ ----------------
        start = time.perf_counter()
        for _ in range(REPS):
            run_mysql_query("SELECT * FROM users")
        mysql_read_avg = (time.perf_counter() - start) / REPS

        start = time.perf_counter()
        for _ in range(REPS):
            list(mongo_db.users.find({}))
        mongo_read_avg = (time.perf_counter() - start) / REPS

        live_rows.append({
            "Test": "Read",
            "Time_Seconds_MySQL": mysql_read_avg,
            "Time_Seconds_MongoDB": mongo_read_avg,
        })

        # ---------------- FEED ----------------
        sample_users, _ = run_mysql_query("SELECT user_id FROM users LIMIT 1")
        feed_user_id = sample_users[0]["user_id"] if sample_users else None

        if feed_user_id is not None:
            start = time.perf_counter()
            for _ in range(REPS):
                run_mysql_query(
                    """
                    SELECT p.post_id FROM posts p
                    JOIN follows f ON p.user_id = f.following_id
                    WHERE f.follower_id = %s
                    ORDER BY p.created_at DESC
                    """,
                    (feed_user_id,)
                )
            mysql_feed_avg = (time.perf_counter() - start) / REPS

            start = time.perf_counter()
            for _ in range(REPS):
                following_ids = [
                    f.get("following_id")
                    for f in mongo_db.follows.find({"follower_id": feed_user_id})
                ]
                if following_ids:
                    list(
                        mongo_db.posts.find(
                            {"user_id": {"$in": following_ids}}
                        ).sort("created_at", -1)
                    )
            mongo_feed_avg = (time.perf_counter() - start) / REPS
        else:
            mysql_feed_avg = None
            mongo_feed_avg = None

        live_rows.append({
            "Test": "Feed",
            "Time_Seconds_MySQL": mysql_feed_avg,
            "Time_Seconds_MongoDB": mongo_feed_avg,
        })

        # ---------------- ACTIVITY AGGREGATION ----------------
        start = time.perf_counter()
        for _ in range(REPS):
            run_mysql_query(
                """
                SELECT p.post_id, COUNT(l.like_id) AS like_count
                FROM posts p
                LEFT JOIN likes l ON p.post_id = l.post_id
                GROUP BY p.post_id
                """
            )
        mysql_agg_avg = (time.perf_counter() - start) / REPS

        start = time.perf_counter()
        for _ in range(REPS):
            list(mongo_db.likes.aggregate([
                {"$group": {"_id": "$post_id", "like_count": {"$sum": 1}}}
            ]))
        mongo_agg_avg = (time.perf_counter() - start) / REPS

        live_rows.append({
            "Test": "Activity Aggregation",
            "Time_Seconds_MySQL": mysql_agg_avg,
            "Time_Seconds_MongoDB": mongo_agg_avg,
        })

        st.session_state["live_benchmark_results"] = pd.DataFrame(live_rows)
        st.session_state["live_benchmark_error"] = insert_err

    if "live_benchmark_results" in st.session_state:

        live_df = st.session_state["live_benchmark_results"]

        if st.session_state.get("live_benchmark_error"):
            st.warning(
                f"Insert test had an issue: "
                f"{st.session_state['live_benchmark_error']}"
            )

        st.subheader("Live Benchmark Results")
        st.dataframe(live_df, use_container_width=True, hide_index=True)

        chart_df = live_df.dropna().set_index("Test")
        if not chart_df.empty:
            st.subheader("Live Performance Comparison")
            st.bar_chart(chart_df)

        for _, row in live_df.iterrows():
            mysql_val = (
                f"{row['Time_Seconds_MySQL']:.6f}s"
                if pd.notna(row["Time_Seconds_MySQL"]) else "N/A"
            )
            mongo_val = (
                f"{row['Time_Seconds_MongoDB']:.6f}s"
                if pd.notna(row["Time_Seconds_MongoDB"]) else "N/A"
            )
            st.write(f"**{row['Test']}** — MySQL: `{mysql_val}` | MongoDB: `{mongo_val}`")

        st.caption(
            f"Averaged over {REPS if 'REPS' in dir() else 5} repetitions, "
            "measured just now against your current database contents."
        )
    else:
        st.info("Click the button above to run the live benchmark.")

    st.markdown("---")

    with st.expander("📁 Historical CSV Benchmark (previously recorded — for reference only)"):

        st.info(
            "These figures come from `benchmark/mysql_results.csv` and "
            "`benchmark/mongo_results.csv` — pre-recorded controlled "
            "experiments from an earlier run. They are **not** live "
            "measurements and may not reflect the current database state "
            "or dataset size."
        )

        mysql_file = "benchmark/mysql_results.csv"
        mongo_file = "benchmark/mongo_results.csv"

        if not os.path.exists(mysql_file):
            st.warning("MySQL benchmark results not found.")
        elif not os.path.exists(mongo_file):
            st.warning("MongoDB benchmark results not found.")
        else:
            mysql_bench = pd.read_csv(mysql_file)
            mongo_bench = pd.read_csv(mongo_file)

            comparison = pd.merge(
                mongo_bench, mysql_bench, on="Test", suffixes=("_MongoDB", "_MySQL")
            )

            st.dataframe(
                comparison[["Test", "Time_Seconds_MongoDB", "Time_Seconds_MySQL"]],
                use_container_width=True,
                hide_index=True
            )

            chart_data = comparison.set_index("Test")[
                ["Time_Seconds_MongoDB", "Time_Seconds_MySQL"]
            ]
            chart_data.columns = ["MongoDB", "MySQL"]
            st.bar_chart(chart_data)

        st.info(
            "These measurements are specific to the current dataset, "
            "hardware and benchmark workload. They should not be treated "
            "as universal database performance rankings."
        )

    st.markdown("---")
    st.subheader("🔬 Live Query-Timing Experiments")
    st.caption(
        "Unlike the CSV benchmarks above, these two experiments run real "
        "queries against your current databases, right now."
    )

    exp_choice = st.radio(
        "Choose an experiment",
        ["Nested Comment Retrieval", "Dynamic Feed Retrieval"],
        horizontal=True
    )

    iteration_counts = [10, 25, 50, 100]

    if exp_choice == "Nested Comment Retrieval":

        posts, err = run_mysql_query("SELECT post_id FROM posts LIMIT 1")

        if err or not posts:
            st.warning(
                "No application data available. Create posts and "
                "comments to run this experiment."
            )
        else:
            test_post_id = posts[0]["post_id"]
            st.caption(f"Using post_id = {test_post_id} for all iterations.")

            if st.button("▶️ Run nested-comment timing experiment"):

                results = []

                for n in iteration_counts:

                    # ---- MySQL timing ----
                    start = time.perf_counter()
                    for _ in range(n):
                        comments, _ = run_mysql_query(
                            "SELECT comment_id FROM comments WHERE post_id = %s",
                            (test_post_id,)
                        )
                        for c in comments:
                            run_mysql_query(
                                "SELECT reply_id FROM comment_replies WHERE comment_id = %s",
                                (c["comment_id"],)
                            )
                    mysql_total = time.perf_counter() - start
                    mysql_avg = mysql_total / n

                    # ---- MongoDB timing ----
                    start = time.perf_counter()
                    for _ in range(n):
                        post_doc = mongo_db.posts.find_one({"post_id": test_post_id})
                        if post_doc and "comments" in post_doc:
                            _ = post_doc.get("comments", [])
                        else:
                            m_comments = list(
                                mongo_db.comments.find({"post_id": test_post_id})
                            )
                            for c in m_comments:
                                list(
                                    mongo_db.comment_replies.find(
                                        {"comment_id": c.get("comment_id")}
                                    )
                                )
                    mongo_total = time.perf_counter() - start
                    mongo_avg = mongo_total / n

                    results.append({
                        "Iterations": n,
                        "MySQL avg (s)": round(mysql_avg, 6),
                        "MongoDB avg (s)": round(mongo_avg, 6),
                    })

                results_df = pd.DataFrame(results)
                st.session_state["nested_perf_results"] = results_df

            if "nested_perf_results" in st.session_state:
                results_df = st.session_state["nested_perf_results"]
                st.dataframe(results_df, use_container_width=True, hide_index=True)
                st.bar_chart(results_df.set_index("Iterations"))
                st.caption(
                    "Experimental measurement — average time per call for "
                    "post_id "
                    f"{test_post_id}, run at increasing iteration counts."
                )

    else:  # Dynamic Feed Retrieval

        users, err = run_mysql_query("SELECT user_id FROM users LIMIT 1")

        if err or not users:
            st.warning(
                "No application data available. Create users, follows and "
                "posts to run this experiment."
            )
        else:
            test_user_id = users[0]["user_id"]
            st.caption(f"Using user_id = {test_user_id} for all iterations.")

            if st.button("▶️ Run dynamic-feed timing experiment"):

                results = []

                for n in iteration_counts:

                    # ---- MySQL timing ----
                    start = time.perf_counter()
                    for _ in range(n):
                        run_mysql_query(
                            """
                            SELECT p.post_id
                            FROM posts p
                            JOIN follows f ON p.user_id = f.following_id
                            WHERE f.follower_id = %s
                            ORDER BY p.created_at DESC
                            """,
                            (test_user_id,)
                        )
                    mysql_total = time.perf_counter() - start
                    mysql_avg = mysql_total / n

                    # ---- MongoDB timing ----
                    start = time.perf_counter()
                    for _ in range(n):
                        following_ids = [
                            f.get("following_id")
                            for f in mongo_db.follows.find(
                                {"follower_id": test_user_id}
                            )
                        ]
                        if following_ids:
                            list(
                                mongo_db.posts.find(
                                    {"user_id": {"$in": following_ids}}
                                ).sort("created_at", -1)
                            )
                    mongo_total = time.perf_counter() - start
                    mongo_avg = mongo_total / n

                    results.append({
                        "Operations": n,
                        "MySQL avg (s)": round(mysql_avg, 6),
                        "MongoDB avg (s)": round(mongo_avg, 6),
                    })

                results_df = pd.DataFrame(results)
                st.session_state["feed_perf_results"] = results_df

            if "feed_perf_results" in st.session_state:
                results_df = st.session_state["feed_perf_results"]
                st.dataframe(results_df, use_container_width=True, hide_index=True)
                st.bar_chart(results_df.set_index("Operations"))
                st.caption(
                    "Experimental measurement — average time per call for "
                    f"user_id {test_user_id}, run at increasing operation counts."
                )


# =========================================================
# SCALABILITY EXPERIMENT
# =========================================================

elif page == "Scalability":

    st.header("📈 Scalability Experiment")
    st.caption(
        "Measures how average feed-retrieval response time changes as "
        "the tested workload (number of repeated operations) increases. "
        "This indicates response-time trends for the tested workload — "
        "it is not a prediction of production scalability."
    )

    users, err = run_mysql_query("SELECT user_id FROM users LIMIT 1")

    if err or not users:
        st.warning(
            "No application data available. Create users, follows and "
            "posts to run this experiment."
        )
    else:
        test_user_id = users[0]["user_id"]
        workloads = [10, 25, 50, 100]

        if st.button("▶️ Run scalability experiment"):

            results = []

            for n in workloads:

                start = time.perf_counter()
                for _ in range(n):
                    run_mysql_query(
                        """
                        SELECT p.post_id
                        FROM posts p
                        JOIN follows f ON p.user_id = f.following_id
                        WHERE f.follower_id = %s
                        """,
                        (test_user_id,)
                    )
                mysql_total = time.perf_counter() - start

                start = time.perf_counter()
                for _ in range(n):
                    following_ids = [
                        f.get("following_id")
                        for f in mongo_db.follows.find({"follower_id": test_user_id})
                    ]
                    if following_ids:
                        list(mongo_db.posts.find({"user_id": {"$in": following_ids}}))
                mongo_total = time.perf_counter() - start

                results.append({
                    "Workload (operations)": n,
                    "MySQL total (s)": round(mysql_total, 6),
                    "MongoDB total (s)": round(mongo_total, 6),
                })

            st.session_state["scalability_results"] = pd.DataFrame(results)

        if "scalability_results" in st.session_state:
            results_df = st.session_state["scalability_results"]
            st.dataframe(results_df, use_container_width=True, hide_index=True)
            st.line_chart(results_df.set_index("Workload (operations)"))
            st.caption(
                "This experiment indicates how response time changes as "
                "the tested workload increases, for this dataset and "
                "hardware only."
            )


# =========================================================
# COMPARISON SUMMARY
# =========================================================

elif page == "Comparison Summary":

    st.header("📋 Comparison Summary")
    st.caption(
        "A neutral summary — qualitative rows describe the documented "
        "implementation; quantitative rows use actual measured results "
        "from the experiments in this dashboard. No rankings or winners "
        "are assigned."
    )

    feed_result = "Not yet measured — run the Dynamic Feed Retrieval experiment"
    comment_result_mysql = "Not yet measured"
    comment_result_mongo = "Not yet measured"
    feed_result_mysql = "Not yet measured"
    feed_result_mongo = "Not yet measured"

    if "feed_perf_results" in st.session_state:
        df = st.session_state["feed_perf_results"]
        feed_result_mysql = f"{df['MySQL avg (s)'].mean():.6f}s (avg across tested iteration counts)"
        feed_result_mongo = f"{df['MongoDB avg (s)'].mean():.6f}s (avg across tested iteration counts)"

    if "nested_perf_results" in st.session_state:
        df = st.session_state["nested_perf_results"]
        comment_result_mysql = f"{df['MySQL avg (s)'].mean():.6f}s (avg across tested iteration counts)"
        comment_result_mongo = f"{df['MongoDB avg (s)'].mean():.6f}s (avg across tested iteration counts)"

    summary_rows = [
        {
            "Dimension": "Data modeling",
            "MySQL": "Relational tables with foreign keys",
            "MongoDB": "Documents, embedded or referenced depending on collection design",
        },
        {
            "Dimension": "Schema flexibility",
            "MySQL": "Fixed schema, enforced by table definitions",
            "MongoDB": "Flexible/document-based schema",
        },
        {
            "Dimension": "Dynamic feed",
            "MySQL": "Built via JOIN across posts, follows, users",
            "MongoDB": "Built via sequential queries (follows.find → posts.find $in)",
        },
        {
            "Dimension": "Nested comments",
            "MySQL": "Related tables (comments, comment_replies) joined by foreign key",
            "MongoDB": "Embedded arrays or separate collections, depending on implementation",
        },
        {
            "Dimension": "Activity data",
            "MySQL": "Separate tables per activity type (likes, shares, views, ...)",
            "MongoDB": "Separate collections per activity type (as currently implemented)",
        },
        {
            "Dimension": "Query style",
            "MySQL": "SQL (JOINs, WHERE clauses)",
            "MongoDB": "Document queries / aggregation pipeline",
        },
        {
            "Dimension": "Measured feed response time (avg)",
            "MySQL": feed_result_mysql,
            "MongoDB": feed_result_mongo,
        },
        {
            "Dimension": "Measured nested-comment response time (avg)",
            "MySQL": comment_result_mysql,
            "MongoDB": comment_result_mongo,
        },
        {
            "Dimension": "Development complexity",
            "MySQL": "Requires schema migrations and explicit joins",
            "MongoDB": "Flexible schema, but relationship logic often moved into application code",
        },
    ]

    st.dataframe(
        pd.DataFrame(summary_rows).set_index("Dimension"),
        use_container_width=True
    )

    st.warning(
        "This table describes measured and documented differences only. "
        "It does not declare either database as universally better — "
        "results are specific to this dataset, schema design, and hardware."
    )


# =========================================================
# FOOTER
# =========================================================

st.sidebar.markdown("---")
st.sidebar.caption("Internal Admin Dashboard")
st.sidebar.caption("MySQL + MongoDB")