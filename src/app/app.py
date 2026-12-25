from fastapi import FastAPI,HTTPException
from app.schemas import PostCreate,PostResponse
app = FastAPI()

text_posts = {
    1: {
        "title": "New Post",
        "content": "Cool test post"
    },
    2: {
        "title": "Python Learning",
        "content": "Started learning Python today."
    },
    3: {
        "title": "Backend Development",
        "content": "Exploring backend development with FastAPI."
    },
    4: {
        "title": "Technology Trends",
        "content": "Artificial Intelligence is changing the world."
    },
    5: {
        "title": "Programming Tips",
        "content": "Practice coding every day to improve your skills."
    },
    6: {
        "title": "Database Basics",
        "content": "Learning SQL and database management."
    },
    7: {
        "title": "Web Development",
        "content": "Building my first web application."
    },
    8: {
        "title": "Learning Journey",
        "content": "Consistency is the key to learning programming."
    },
    9: {
        "title": "FastAPI Project",
        "content": "Created my first API endpoint using FastAPI."
    },
    10: {
        "title": "Coding Challenge",
        "content": "Solved an interesting programming problem today."
    }
}

# /post is the path where we will see the output
@app.get("/posts")

def get_all_posts (limit:int =None):
    # limit is the id no upto which you want to filter the search
    if limit:
        return list(text_posts.values())[:limit]
    return text_posts


@app.get("/posts/{id}")
def get_post(id:int)->PostResponse:
    # if post not found it gives error
    if id not in text_posts:
        raise HTTPException(status_code=404,detail="Post not found ")

    else:
        return text_posts.get(id)


@app.post("/post")

# it recieves the request body 
# the fun says that it return the data that matches the schema PostCreate otherwise it givess an error 
def create_post(post:PostCreate)-> PostResponse:
    new_post = {"title":post.title,"content":post.content}
    text_posts[max(text_posts.keys())+1] = new_post
    return new_post

