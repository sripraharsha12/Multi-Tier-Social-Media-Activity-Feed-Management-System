import json
import streamlit as st
import requests

API = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Social Media DBMS",
    page_icon="📱",
    layout="wide"
)

# ==================================================
# SESSION STATE
# ==================================================

defaults = {
    "logged_in": False,
    "user_id": None,
    "user_name": "",
    "user_email": "",
    "page": "Home",
    "chat_with_id": None,
    "chat_with_name": None,
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==================================================
# SMALL HELPERS
# ==================================================

def api_get(path):
    try:
        return requests.get(f"{API}{path}", timeout=10)
    except requests.exceptions.ConnectionError:
        return None
    except requests.exceptions.RequestException:
        return None


def api_post(path, **kwargs):
    try:
        return requests.post(f"{API}{path}", timeout=30, **kwargs)
    except requests.exceptions.ConnectionError:
        return None
    except requests.exceptions.RequestException:
        return None


def api_put(path, **kwargs):
    try:
        return requests.put(f"{API}{path}", timeout=10, **kwargs)
    except requests.exceptions.ConnectionError:
        return None
    except requests.exceptions.RequestException:
        return None


def api_delete(path, **kwargs):
    try:
        return requests.delete(f"{API}{path}", timeout=10, **kwargs)
    except requests.exceptions.ConnectionError:
        return None
    except requests.exceptions.RequestException:
        return None


def error_text(response):
    if response is None:
        return "FastAPI server is not running."
    try:
        return response.json().get("detail", response.text)
    except Exception:
        return response.text


def resolve_user_id(username, show_error=True):
    username = username.strip()
    if not username:
        return None

    response = api_get(
        f"/users/by-username/{requests.utils.quote(username)}"
    )

    if response is None:
        if show_error:
            st.error("FastAPI server is not running.")
        return None

    if response.status_code == 200:
        return response.json().get("user_id")

    if show_error:
        st.error(error_text(response))

    return None


def get_unread_count():
    response = api_get(
        f"/notifications/unread/{st.session_state.user_id}"
    )
    if response is not None and response.status_code == 200:
        return response.json().get("unread_count", 0)
    return 0


# ==================================================
# LOGIN / CREATE ACCOUNT
# ==================================================

if not st.session_state.logged_in:

    st.markdown(
        """
        <style>
        .auth-title {
            text-align:center;
            font-size:38px;
            font-weight:700;
            margin-top:40px;
        }
        .auth-subtitle {
            text-align:center;
            color:#666;
            margin-bottom:35px;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="auth-title">📱 Social Media</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="auth-subtitle">Activity & Feed Management System</div>',
        unsafe_allow_html=True
    )

    _, center, _ = st.columns([1, 2, 1])

    with center:
        tab1, tab2 = st.tabs(["🔐 Login", "📝 Create Account"])

        with tab1:
            st.subheader("Welcome back")

            login_email = st.text_input("Email", key="login_email")
            login_password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            if st.button("Login", use_container_width=True):
                if not login_email or not login_password:
                    st.warning("Please enter email and password.")
                else:
                    response = api_post(
                        "/users/login",
                        json={
                            "email": login_email,
                            "password": login_password
                        }
                    )

                    if response is not None and response.status_code == 200:
                        result = response.json()
                        st.session_state.logged_in = True
                        st.session_state.user_id = result["user_id"]
                        st.session_state.user_name = result["name"]
                        st.session_state.user_email = result["email"]
                        st.rerun()
                    else:
                        st.error(error_text(response))

        with tab2:
            st.subheader("Create your account")

            new_name = st.text_input("Name", key="register_name")
            new_email = st.text_input("Email", key="register_email")
            new_password = st.text_input(
                "Password",
                type="password",
                key="register_password"
            )

            if st.button("Create Account", use_container_width=True):
                if not new_name or not new_email or not new_password:
                    st.warning("Please fill all fields.")
                else:
                    response = api_post(
                        "/users/",
                        json={
                            "name": new_name,
                            "email": new_email,
                            "password": new_password
                        }
                    )

                    if response is not None and response.status_code == 200:
                        result = response.json()
                        st.session_state.logged_in = True
                        st.session_state.user_id = result["user_id"]
                        st.session_state.user_name = new_name
                        st.session_state.user_email = new_email
                        st.rerun()
                    else:
                        st.error(error_text(response))

    st.stop()


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.header("👤 My Profile")
st.sidebar.write(f"**Name:** {st.session_state.user_name}")
st.sidebar.write(f"**Email:** {st.session_state.user_email}")
st.sidebar.write(f"**User ID:** {st.session_state.user_id}")

unread = get_unread_count()
if unread:
    st.sidebar.info(f"🔔 {unread} unread notification(s)")

if st.sidebar.button("🚪 Logout", use_container_width=True):
    st.session_state.logged_in = False
    st.session_state.user_id = None
    st.session_state.user_name = ""
    st.session_state.user_email = ""
    st.session_state.page = "Home"
    st.rerun()

# ==================================================
# FOLLOW USER
# ==================================================

st.sidebar.markdown("---")
st.sidebar.header("👥 Follow User")

follow_mode = st.sidebar.radio(
    "Find user by",
    ["Username", "User ID"],
    horizontal=True
)

if follow_mode == "Username":
    target_username = st.sidebar.text_input(
        "Username",
        key="follow_username"
    )
    target_user_id = None
else:
    target_user_id = st.sidebar.number_input(
        "User ID",
        min_value=1,
        value=2,
        step=1
    )

c1, c2 = st.sidebar.columns(2)

with c1:
    if st.button("Follow", use_container_width=True):
        resolved = target_user_id
        if follow_mode == "Username":
            resolved = resolve_user_id(target_username)

        if resolved:
            response = api_post(
                "/follows/",
                json={
                    "follower_id": st.session_state.user_id,
                    "following_id": int(resolved)
                }
            )
            if response is not None and response.status_code == 200:
                st.success("Following!")
                st.rerun()
            else:
                st.error(error_text(response))

with c2:
    if st.button("Unfollow", use_container_width=True):
        resolved = target_user_id
        if follow_mode == "Username":
            resolved = resolve_user_id(target_username)

        if resolved:
            response = api_delete(
                "/follows/",
                json={
                    "follower_id": st.session_state.user_id,
                    "following_id": int(resolved)
                }
            )
            if response is not None and response.status_code == 200:
                st.success("Unfollowed!")
                st.rerun()
            else:
                st.error(error_text(response))


# ==================================================
# NAVIGATION
# ==================================================

st.title("📱 Social Media Activity & Feed Management System")
st.write(f"Welcome, **{st.session_state.user_name}**! 👋")

st.markdown("---")

nav = st.columns(7)

pages = [
    ("🏠 Home", "Home"),
    ("➕ Create Post", "Create Post"),
    ("📝 My Posts", "My Posts"),
    ("👥 Followers", "Followers"),
    ("➡️ Following", "Following"),
    ("🔔 Notifications", "Notifications"),
    ("✉️ Messages", "Messages"),
]

for col, (label, page) in zip(nav, pages):
    with col:
        if st.button(label, use_container_width=True):
            st.session_state.page = page
            st.rerun()

st.markdown("---")


# ==================================================
# COMMENTS + REPLIES
# ==================================================

def show_comments(post_id, prefix):
    response = api_get(f"/comments/{post_id}")

    if response is None:
        st.warning("Cannot connect to backend.")
        return

    if response.status_code != 200:
        st.error(error_text(response))
        return

    comments = response.json()

    if not comments:
        st.caption("No comments yet.")
        return

    st.markdown("**💬 Comments**")

    for comment in comments:
        comment_id = comment.get("comment_id")
        comment_user = comment.get("name", "User")
        comment_text = comment.get("comment_text", "")
        replies = comment.get("replies", [])

        with st.container(border=True):
            st.markdown(f"**👤 {comment_user}**")
            st.write(comment_text)

            if replies:
                st.markdown("**↳ Replies**")
                for reply in replies:
                    st.markdown(
                        f"↳ **{reply.get('name', 'User')}:** "
                        f"{reply.get('reply_text', '')}"
                    )

            reply_key = f"reply_open_{prefix}_{comment_id}"

            if st.button(
                "↩️ Reply",
                key=f"reply_button_{prefix}_{comment_id}"
            ):
                st.session_state[reply_key] = True
                st.rerun()

            if st.session_state.get(reply_key, False):
                reply_text = st.text_input(
                    "Write a reply",
                    key=f"reply_text_{prefix}_{comment_id}"
                )

                if st.button(
                    "Post Reply",
                    key=f"reply_post_{prefix}_{comment_id}"
                ):
                    if not reply_text.strip():
                        st.warning("Please enter a reply.")
                    else:
                        reply_response = api_post(
                            "/comments/reply",
                            json={
                                "user_id": st.session_state.user_id,
                                "comment_id": comment_id,
                                "reply_text": reply_text.strip()
                            }
                        )

                        if (
                            reply_response is not None
                            and reply_response.status_code == 200
                        ):
                            st.session_state[reply_key] = False
                            st.rerun()
                        else:
                            st.error(error_text(reply_response))


# ==================================================
# SHOW POST
# ==================================================

def show_post(post, prefix="post"):

    post_id = post.get("post_id")
    if not post_id:
        return

    name = post.get("name", "User")
    post_type = post.get("post_type", "text")
    caption = post.get("caption") or ""

    likes = post.get("likes", 0)
    comments = post.get("comments", 0)
    shares = post.get("shares", 0)
    views = post.get("views", 0)

    with st.container(border=True):

        st.markdown(f"### 👤 {name}")
        st.caption(f"{post_type.upper()} POST")

        if caption:
            st.write(caption)

        media_url = (
            post.get("media_url")
            or post.get("media_path")
            or post.get("file_url")
            or post.get("media")
        )

        if media_url:
            if not media_url.startswith("http"):
                media_url = f"{API}/{media_url.lstrip('/')}"

            try:
                if post_type == "image":
                    st.image(media_url, use_container_width=True)
                elif post_type == "video":
                    st.video(media_url)
            except Exception:
                st.warning("Media could not be loaded.")

        if post_type == "poll":
            poll_response = api_get(f"/polls/{post_id}")
            status_response = api_get(
                f"/polls/status/{post_id}/{st.session_state.user_id}"
            )

            if poll_response is not None and poll_response.status_code == 200:
                poll_data = poll_response.json()
                poll_options = poll_data.get("options", [])
                vote_counts = poll_data.get("votes", [])

                voted = False
                voted_index = None
                voted_option = None

                if status_response is not None and status_response.status_code == 200:
                    status_data = status_response.json()
                    voted = status_data.get("voted", False)
                    voted_index = status_data.get("option_index")
                    voted_option = status_data.get("option")

                st.markdown("**📊 Poll**")

                if poll_options:
                    if voted:
                        st.success(f"✓ You voted: {voted_option}")
                        for i, option in enumerate(poll_options):
                            count = vote_counts[i] if i < len(vote_counts) else 0
                            st.write(f"🔘 {option} — {count} vote(s)")
                    else:
                        labels = [
                            f"{option} — {vote_counts[i] if i < len(vote_counts) else 0} vote(s)"
                            for i, option in enumerate(poll_options)
                        ]
                        selected = st.radio(
                            "Choose an option",
                            labels,
                            key=f"{prefix}_poll_choice_{post_id}"
                        )

                        if st.button(
                            "🗳️ Vote",
                            key=f"{prefix}_poll_vote_{post_id}"
                        ):
                            selected_index = labels.index(selected)
                            vote_response = api_post(
                                "/polls/vote",
                                json={
                                    "user_id": st.session_state.user_id,
                                    "post_id": post_id,
                                    "option_index": selected_index
                                }
                            )

                            if vote_response is not None and vote_response.status_code == 200:
                                st.rerun()
                            else:
                                st.error(error_text(vote_response))
            elif poll_response is not None:
                st.warning("Poll options are not available yet.")

        st.caption(
            f"❤️ {likes}   💬 {comments}   "
            f"🔄 {shares}   👁️ {views}"
        )

        owner = (
            str(post.get("user_id")) ==
            str(st.session_state.user_id)
        )

        cols = st.columns(5 if owner else 4)

        # LIKE / UNLIKE
        with cols[0]:
            like_status = api_get(
                f"/likes/status/{post_id}/{st.session_state.user_id}"
            )
            liked = False
            if like_status is not None and like_status.status_code == 200:
                liked = like_status.json().get("liked", False)

            label = "💔 Unlike" if liked else "❤️ Like"

            if st.button(label, key=f"{prefix}_like_{post_id}"):
                response = api_post(
                    "/likes/",
                    json={
                        "user_id": st.session_state.user_id,
                        "post_id": post_id
                    }
                )

                if response is not None and response.status_code == 200:
                    st.rerun()
                else:
                    st.error(error_text(response))

        # COMMENTS
        with cols[1]:
            if st.button(
                "💬 Comments",
                key=f"{prefix}_comments_{post_id}"
            ):
                st.session_state[
                    f"comments_open_{prefix}_{post_id}"
                ] = not st.session_state.get(
                    f"comments_open_{prefix}_{post_id}",
                    False
                )
                st.rerun()

        # SHARE
        with cols[2]:
            if st.button(
                "🔄 Share",
                key=f"{prefix}_share_{post_id}"
            ):
                st.session_state[
                    f"share_open_{prefix}_{post_id}"
                ] = not st.session_state.get(
                    f"share_open_{prefix}_{post_id}",
                    False
                )
                st.rerun()

        # VIEW
        with cols[3]:
            if st.button(
                "👁️ View",
                key=f"{prefix}_view_{post_id}"
            ):
                response = api_post(
                    "/views/",
                    json={
                        "user_id": st.session_state.user_id,
                        "post_id": post_id
                    }
                )

                if response is not None and response.status_code == 200:
                    st.rerun()
                else:
                    st.error(error_text(response))

        # DELETE
        if owner:
            with cols[4]:
                if st.button(
                    "🗑️ Delete",
                    key=f"{prefix}_delete_{post_id}"
                ):
                    response = api_delete(
                        f"/posts/{post_id}"
                    )

                    if response is not None and response.status_code == 200:
                        st.rerun()
                    else:
                        st.error(error_text(response))

        # ------------------------------------------
        # COMMENT AREA
        # ------------------------------------------

        if st.session_state.get(
            f"comments_open_{prefix}_{post_id}",
            False
        ):
            comment_text = st.text_input(
                "Write a comment",
                key=f"{prefix}_comment_text_{post_id}"
            )

            if st.button(
                "Post Comment",
                key=f"{prefix}_post_comment_{post_id}"
            ):
                if not comment_text.strip():
                    st.warning("Please enter a comment.")
                else:
                    response = api_post(
                        "/comments/",
                        json={
                            "user_id": st.session_state.user_id,
                            "post_id": post_id,
                            "comment_text": comment_text.strip()
                        }
                    )

                    if response is not None and response.status_code == 200:
                        st.rerun()
                    else:
                        st.error(error_text(response))

            show_comments(post_id, prefix)

        # ------------------------------------------
        # SHARE AREA
        # ------------------------------------------

        if st.session_state.get(
            f"share_open_{prefix}_{post_id}",
            False
        ):
            share_type = st.radio(
                "Share type",
                ["Repost to my activity", "Send to a user"],
                key=f"{prefix}_share_type_{post_id}"
            )

            if share_type == "Repost to my activity":

                if st.button(
                    "Confirm Repost",
                    key=f"{prefix}_confirm_repost_{post_id}"
                ):
                    response = api_post(
                        "/shares/",
                        json={
                            "user_id": st.session_state.user_id,
                            "post_id": post_id,
                            "share_type": "repost"
                        }
                    )

                    if response is not None and response.status_code == 200:
                        st.success("Post reposted!")
                        st.rerun()
                    else:
                        st.error(error_text(response))

            else:
                username = st.text_input(
                    "Send to username",
                    key=f"{prefix}_share_username_{post_id}"
                )

                if st.button(
                    "Send Shared Post",
                    key=f"{prefix}_send_share_{post_id}"
                ):
                    recipient_id = resolve_user_id(username)

                    if recipient_id:
                        response = api_post(
                            "/shares/",
                            json={
                                "user_id": st.session_state.user_id,
                                "post_id": post_id,
                                "share_type": "message",
                                "recipient_id": int(recipient_id)
                            }
                        )

                        if (
                            response is not None
                            and response.status_code == 200
                        ):
                            st.success("Shared post sent!")
                            st.rerun()
                        else:
                            st.error(error_text(response))


# ==================================================
# HOME
# ==================================================

if st.session_state.page == "Home":

    st.header("🏠 Home Feed")
    st.caption("Posts from people you follow")

    if st.button("🔄 Refresh Feed"):
        st.rerun()

    response = api_get(
        f"/feed/{st.session_state.user_id}"
    )

    if response is None:
        st.error("Cannot connect to FastAPI.")
    elif response.status_code != 200:
        st.error(error_text(response))
    else:
        posts = response.json()

        if not posts:
            st.info(
                "Your feed is empty. Follow some users to see their posts."
            )
        else:
            for post in posts:
                show_post(post, "feed")


# ==================================================
# CREATE POST
# ==================================================

elif st.session_state.page == "Create Post":

    st.header("➕ Create Post")

    post_type = st.selectbox(
        "Post Type",
        ["text", "image", "video", "poll"]
    )

    caption = st.text_area(
        "Caption",
        placeholder="What's on your mind?"
    )

    media_file = None
    poll_options = []

    if post_type == "image":
        media_file = st.file_uploader(
            "Upload Image",
            type=["jpg", "jpeg", "png", "gif", "webp"]
        )

    elif post_type == "video":
        media_file = st.file_uploader(
            "Upload Video",
            type=["mp4", "mov", "avi", "mkv", "webm"]
        )

    elif post_type == "poll":

        st.subheader("📊 Poll Options")

        for i in range(4):
            value = st.text_input(
                f"Option {i + 1}" +
                (" (optional)" if i >= 2 else ""),
                key=f"poll_option_{i}"
            )
            if value.strip():
                poll_options.append(value.strip())

    if st.button("🚀 Publish Post"):

        if not caption.strip():
            st.warning("Please enter a caption.")
            st.stop()

        if post_type in ["image", "video"] and media_file is None:
            st.warning(f"Please upload a {post_type} file.")
            st.stop()

        if post_type == "poll" and len(poll_options) < 2:
            st.warning("Please provide at least 2 poll options.")
            st.stop()

        data = {
            "user_id": st.session_state.user_id,
            "post_type": post_type,
            "caption": caption
        }

        if post_type == "poll":
            data["poll_options"] = json.dumps(poll_options)

        files = None

        if media_file is not None:
            files = {
                "media": (
                    media_file.name,
                    media_file.getvalue(),
                    media_file.type
                )
            }

        response = api_post(
            "/posts/",
            data=data,
            files=files
        )

        if response is not None and response.status_code == 200:
            if post_type == "poll":
                result = response.json()
                new_post_id = result.get("post_id")
                if not new_post_id:
                    posts_after_create = api_get("/posts/")
                    if posts_after_create is not None and posts_after_create.status_code == 200:
                        candidates = [p for p in posts_after_create.json() if str(p.get("user_id")) == str(st.session_state.user_id) and p.get("post_type") == "poll"]
                        if candidates:
                            new_post_id = max(candidates, key=lambda p: int(p.get("post_id", 0))).get("post_id")
                if new_post_id:
                    setup = api_put(
                        f"/polls/setup/{new_post_id}",
                        json={"options": poll_options}
                    )
                    if setup is None or setup.status_code != 200:
                        st.error("Post was created, but poll options could not be saved.")
                        st.stop()
            st.success("✅ Post published successfully!")
            st.rerun()
        else:
            st.error(error_text(response))


# ==================================================
# MY POSTS
# ==================================================

elif st.session_state.page == "My Posts":

    st.header("📝 My Posts")

    response = api_get("/posts/")

    if response is None:
        st.error("Cannot connect to FastAPI.")
    elif response.status_code != 200:
        st.error(error_text(response))
    else:

        posts = [
            post for post in response.json()
            if str(post.get("user_id")) ==
            str(st.session_state.user_id)
        ]

        if not posts:
            st.info("You haven't created any posts yet.")
        else:
            for post in posts:
                show_post(post, "my")


# ==================================================
# FOLLOWERS
# ==================================================

elif st.session_state.page == "Followers":

    st.header("👥 Followers")

    response = api_get(
        f"/follows/followers/{st.session_state.user_id}"
    )

    if response is None:
        st.error("Cannot connect to FastAPI.")
    elif response.status_code != 200:
        st.error(error_text(response))
    else:
        followers = response.json()

        if not followers:
            st.info("You don't have any followers yet.")
        else:
            for follower in followers:
                with st.container(border=True):
                    st.markdown(
                        f"### 👤 {follower.get('name', 'Unknown User')}"
                    )
                    st.caption(
                        f"User ID: {follower.get('follower_id')}"
                    )


# ==================================================
# FOLLOWING
# ==================================================

elif st.session_state.page == "Following":

    st.header("➡️ Following")

    response = api_get(
        f"/follows/{st.session_state.user_id}"
    )

    if response is None:
        st.error("Cannot connect to FastAPI.")
    elif response.status_code != 200:
        st.error(error_text(response))
    else:
        following = response.json()

        if not following:
            st.info("You are not following anyone yet.")
        else:
            for person in following:
                with st.container(border=True):
                    st.markdown(
                        f"### 👤 {person.get('name', 'Unknown User')}"
                    )
                    st.caption(
                        f"User ID: {person.get('following_id')}"
                    )


# ==================================================
# NOTIFICATIONS
# ==================================================

elif st.session_state.page == "Notifications":

    st.header("🔔 Notifications")

    c1, c2 = st.columns([3, 1])

    with c2:
        if st.button("Mark all read", use_container_width=True):
            response = api_put(
                f"/notifications/read/{st.session_state.user_id}"
            )

            if response is not None and response.status_code == 200:
                st.rerun()
            else:
                st.error(error_text(response))

    response = api_get(
        f"/notifications/{st.session_state.user_id}"
    )

    if response is None:
        st.error("Cannot connect to FastAPI.")
    elif response.status_code != 200:
        st.error(error_text(response))
    else:

        notifications = response.json()

        if not notifications:
            st.info("You're all caught up — no notifications yet.")
        else:

            for note in notifications:

                ntype = note.get("type", "activity")
                message = note.get("message", "")
                is_read = note.get("is_read", False)
                created_at = note.get("created_at", "")

                icon = {
                    "like": "❤️",
                    "comment": "💬",
                    "reply": "↩️",
                    "follow": "👥",
                    "share": "🔄",
                    "share_message": "📤",
                    "message": "✉️",
                    "poll_vote": "🗳️"
                }.get(ntype, "🔔")

                with st.container(border=True):

                    if is_read:
                        st.write(f"{icon} {message}")
                    else:
                        st.markdown(
                            f"**{icon} {message}**"
                        )

                    if created_at:
                        st.caption(str(created_at))

                    # For comments/replies, let the user open the exact post
                    # and reply without searching through the feed manually.
                    post_id = note.get("post_id")
                    if ntype in ("comment", "reply") and post_id:
                        view_key = f"notification_post_{note.get('notification_id', post_id)}"

                        if st.button(
                            "👁️ View post & reply",
                            key=view_key
                        ):
                            st.session_state[
                                f"notification_show_post_{note.get('notification_id', post_id)}"
                            ] = True
                            st.session_state[
                                f"comments_open_notification_{note.get('notification_id', post_id)}_{post_id}"
                            ] = True
                            st.rerun()

                        if st.session_state.get(
                            f"notification_show_post_{note.get('notification_id', post_id)}",
                            False
                        ):
                            posts_response = api_get("/posts/")

                            if (
                                posts_response is not None
                                and posts_response.status_code == 200
                            ):
                                matching_posts = [
                                    p for p in posts_response.json()
                                    if str(p.get("post_id")) == str(post_id)
                                ]

                                if matching_posts:
                                    notification_prefix = (
                                        f"notification_{note.get('notification_id', post_id)}"
                                    )
                                    st.markdown("**📌 Post connected to this notification**")
                                    show_post(matching_posts[0], notification_prefix)
                                else:
                                    st.warning("This post is no longer available.")
                            else:
                                st.error("Could not load the related post.")


# ==================================================
# MESSAGES
# ==================================================

elif st.session_state.page == "Messages":

    st.header("✉️ Messages")

    # Message/share notifications are shown here too, so users do not have to
    # switch to the general Notifications page to discover a new message.
    notification_response = api_get(f"/notifications/{st.session_state.user_id}")
    if notification_response is not None and notification_response.status_code == 200:
        message_notifications = [
            n for n in notification_response.json()
            if n.get("type") in ("message", "share_message")
        ]
        if message_notifications:
            with st.expander(f"📨 Message notifications ({len(message_notifications)})", expanded=True):
                for n in message_notifications[:10]:
                    sender_name = n.get("sender_name", "Someone")
                    st.write(f"📩 **{sender_name}:** {n.get('message','')}")
                    if n.get("created_at"):
                        st.caption(str(n.get("created_at")))

    conv_col, chat_col = st.columns([1, 2])

    # ----------------------------------------------
    # CONVERSATIONS
    # ----------------------------------------------

    with conv_col:

        st.subheader("Conversations")

        if st.button(
            "🔄 Refresh",
            key="refresh_conversations"
        ):
            st.rerun()

        response = api_get(
            f"/messages/conversations/{st.session_state.user_id}"
        )

        conversations = []

        if response is not None and response.status_code == 200:
            conversations = response.json()

        elif response is not None:
            st.error(error_text(response))

        for conversation in conversations:

            other_id = conversation.get("other_user_id")
            other_name = conversation.get(
                "other_username",
                "Unknown"
            )
            last_message = conversation.get(
                "last_message",
                ""
            )

            label = (
                f"👤 {other_name}\n"
                f"{last_message[:30]}"
            )

            if st.button(
                label,
                key=f"conversation_{other_id}",
                use_container_width=True
            ):
                st.session_state.chat_with_id = other_id
                st.session_state.chat_with_name = other_name
                st.rerun()

        st.markdown("---")
        st.caption("Start a new conversation")

        new_username = st.text_input(
            "Username",
            key="new_conversation_username"
        )

        if st.button(
            "Start Chat",
            key="start_chat"
        ):

            recipient_id = resolve_user_id(new_username)

            if recipient_id:

                st.session_state.chat_with_id = recipient_id
                st.session_state.chat_with_name = (
                    new_username.strip()
                )

                st.rerun()

    # ----------------------------------------------
    # CHAT
    # ----------------------------------------------

    with chat_col:

        chat_with_id = st.session_state.get("chat_with_id")
        chat_with_name = st.session_state.get("chat_with_name")

        if not chat_with_id:

            st.info(
                "Select a conversation or start a new one."
            )

        else:

            st.subheader(
                f"Chat with {chat_with_name}"
            )

            if st.button(
                "🔄 Refresh Chat",
                key="refresh_chat"
            ):
                st.rerun()

            response = api_get(
                f"/messages/"
                f"{st.session_state.user_id}/"
                f"{chat_with_id}"
            )

            if response is None:
                st.error("Cannot connect to FastAPI.")

            elif response.status_code != 200:
                st.error(error_text(response))

            else:

                messages = response.json()

                chat_box = st.container(
                    height=400,
                    border=True
                )

                with chat_box:

                    if not messages:
                        st.caption(
                            "No messages yet. Say hello! 👋"
                        )

                    for message in messages:

                        sender_id = message.get(
                            "sender_id"
                        )
                        message_text = message.get(
                            "message_text",
                            ""
                        )
                        created_at = message.get(
                            "created_at",
                            ""
                        )

                        is_shared_post = (
                            message_text.startswith(
                                "[Shared Post #"
                            )
                        )

                        if str(sender_id) == str(
                            st.session_state.user_id
                        ):

                            st.markdown(
                                f"<div style='text-align:right;'>"
                                f"🧑 <b>You:</b> "
                                f"{message_text}"
                                f"<br>"
                                f"<span style='color:#888;"
                                f"font-size:11px;'>"
                                f"{created_at}"
                                f"</span></div>",
                                unsafe_allow_html=True
                            )

                        else:

                            st.markdown(
                                f"👤 <b>{chat_with_name}:</b> "
                                f"{message_text}",
                                unsafe_allow_html=True
                            )

                            if is_shared_post:

                                try:
                                    post_id = int(
                                        message_text
                                        .split("#")[1]
                                        .split("]")[0]
                                    )

                                    post_response = api_get(
                                        f"/posts/"
                                    )

                                    if (
                                        post_response is not None
                                        and post_response.status_code == 200
                                    ):
                                        shared_posts = [
                                            p for p in
                                            post_response.json()
                                            if str(p.get("post_id")) ==
                                            str(post_id)
                                        ]

                                        if shared_posts:
                                            st.caption(
                                                "📌 Shared post preview"
                                            )
                                            show_post(
                                                shared_posts[0],
                                                f"shared_{message.get('message_id')}"
                                            )

                                except Exception:
                                    pass

                            st.caption(str(created_at))

            st.markdown("---")

            new_message = st.text_input(
                "Type a message",
                key="message_input"
            )

            if st.button(
                "📤 Send",
                use_container_width=True
            ):

                if not new_message.strip():

                    st.warning("Message cannot be empty.")

                else:

                    response = api_post(
                        "/messages/",
                        json={
                            "sender_id":
                                st.session_state.user_id,
                            "receiver_id":
                                chat_with_id,
                            "message_text":
                                new_message.strip()
                        }
                    )

                    if (
                        response is not None
                        and response.status_code == 200
                    ):
                        st.rerun()
                    else:
                        st.error(error_text(response))


# ==================================================
# FOOTER
# ==================================================

st.sidebar.markdown("---")
st.sidebar.write("🗄️ **Database:** MySQL + MongoDB")
st.sidebar.write("⚡ **Backend:** FastAPI")
st.sidebar.write("🎨 **Frontend:** Streamlit")
