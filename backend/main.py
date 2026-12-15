from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes.user_routes import router as user_router
from routes.post_routes import router as post_router
from routes.like_routes import router as like_router
from routes.comment_routes import router as comment_router
from routes.share_routes import router as share_router
from routes.view_routes import router as view_router
from routes.follow_routes import router as follow_router
from routes.feed_routes import router as feed_router

from routes.mongo_user_routes import router as mongo_user_router
from routes.mongo_post_routes import router as mongo_post_router
from routes.mongo_follow_routes import router as mongo_follow_router
from routes.mongo_feed_routes import router as mongo_feed_router
from routes.mongo_activity_routes import router as mongo_activity_router

from routes.message_routes import router as message_router
from routes.notification_routes import router as notification_router
from routes.poll_routes import router as poll_router


app = FastAPI(
    title="Social Media DBMS API",
    description="MySQL and MongoDB Social Media Activity and Feed Management System",
    version="1.0.0"
)


# ==================================================
# STATIC FILES
# ==================================================

app.mount(
    "/uploads",
    StaticFiles(directory="uploads"),
    name="uploads"
)


# ==================================================
# MYSQL ROUTES
# ==================================================

app.include_router(user_router)
app.include_router(post_router)
app.include_router(like_router)
app.include_router(comment_router)
app.include_router(share_router)
app.include_router(view_router)
app.include_router(follow_router)
app.include_router(feed_router)

app.include_router(message_router)
app.include_router(notification_router)

# POLL ROUTES
app.include_router(poll_router)


# ==================================================
# MONGODB ROUTES
# ==================================================

app.include_router(mongo_user_router)
app.include_router(mongo_post_router)
app.include_router(mongo_follow_router)
app.include_router(mongo_feed_router)
app.include_router(mongo_activity_router)


# ==================================================
# HOME
# ==================================================

@app.get("/")
def home():
    return {
        "message": "Social Media DBMS API is running"
    }