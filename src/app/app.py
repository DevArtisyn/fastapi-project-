from fastapi import FastAPI,HTTPException,File,UploadFile,Form,Depends
from app.schemas import PostCreate,PostResponse,UserCreate,UserRead,UserUpdate
from app.db import Post, User, create_db_and_table, get_async_session
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from app.images import imagekit
import shutil
import os
import tempfile
import uuid
from app.users import auth_backend , current_active_user, fastapi_users



@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_and_table()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(fastapi_users.get_auth_router(auth_backend),prefix="/auth/jwt" , tags=["auth"])
app.include_router(fastapi_users.get_register_router(UserRead,UserCreate),prefix="/auth",tags=["auth"])
app.include_router(fastapi_users.get_verify_router(UserRead),prefix="/auth",tags=["auth"])
app.include_router(fastapi_users.get_users_router(UserRead,UserUpdate),prefix="/users",tags=["users"])




@app.post("/upload")
async def upload_file(

    # we can recive a file object through this File()
    file: UploadFile = File(...),
    caption: str = Form(""),
    user: User = Depends(current_active_user), 
    # we get the async session by calling this session and pass it to variable 
    # we can use the database inside this function 
    session: AsyncSession = Depends(get_async_session)
):


    temp_file_path = None

    try:
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=os.path.splitext(file.filename or "")[1]
        ) as temp_file:

            temp_file_path = temp_file.name
            shutil.copyfileobj(file.file, temp_file)

        with open(temp_file_path, "rb") as file_to_upload:
            upload_result = imagekit.files.upload(
                file=file_to_upload,
                file_name=file.filename or "upload",
                use_unique_file_name=True,
                tags=["backend-upload"],
            )

        if upload_result and upload_result.url:
            post = Post(
                user_id=user.id,
                caption=caption,
                url=upload_result.url,
                file_type="photo",
                file_name=file.filename
            )

            # Stage the post for insertion
            session.add(post)

            # Save the post to the database
            await session.commit()

            # Refresh the object to retrieve generated values
            await session.refresh(post)

            return post

        raise HTTPException(
            status_code=500,
            detail="Image upload failed"
        )

    except Exception as e:
        await session.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading file: {str(e)}"
        )

    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.unlink(temp_file_path)

        file.file.close()
        
        

# we can check the post at this route 
@app.get("/feed")
async def get_feed(
    session: AsyncSession = Depends(get_async_session),
      user: User = Depends(current_active_user), 
):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    posts = [row[0] for row in result.all()]

    result = await session.execute(select(User))
    users= [row[0] for row in result.all()]
    user_dict = {u.id: u.email for u in users}

    posts_data = []
    for post in posts:
        posts_data.append(
            {
                "id":str(post.id),
                "user_id":str(post.user_id),
                "caption": post.caption ,
                "url": post.url,
                "file_type": post.file_type,
                "file_name": post.file_name,
                "created_at": post.created_at.isoformat(),
                # gives timespan format we can actually read
                "is_owner": post.user_id == user.id,
                "email": user_dict.get(post.user_id ,"Unknown")
            }
        )

    return {"post": posts_data}

# post id is string by default but we want the object
@app.delete("/post/{post_id}")
async def delete_post(post_id:str,session: AsyncSession = Depends(get_async_session),user:User = Depends(current_active_user)):
    try:
        post_uuid = uuid.UUID(post_id)

        result= await session.execute(select(Post).where(Post.id == post_uuid))
        post = result.scalars().first()

        if not post:
            raise HTTPException(status_code=404,detail="Post not found ")


        if post.user_id != user.id:
            raise HTTPException(status_code=403, detail="you don't have permission to delete this post ")
        await session.delete(post)
        await session.commit()

        return {"success":True,"message":"Post deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500,detail=str(e))