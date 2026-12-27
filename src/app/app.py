from fastapi import FastAPI,HTTPException,File,UploadFile,Form,Depends
from app.schemas import PostCreate,PostResponse
from app.db import Post , create_db_and_table , get_async_session
from sqlalchemy.ext.asyncio import AsyncSession
from contextlib import asynccontextmanager
from sqlalchemy import select
from app.images import imagekit
import shutil
import os
import tempfile
import uuid




@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_and_table()
    yield

app = FastAPI(lifespan=lifespan)

@app.post("/upload")
async def upload_file(

    # we can recive a file object through this File()
    file: UploadFile = File(...),
    caption: str = Form(""),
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
    session: AsyncSession = Depends(get_async_session)
):
    result = await session.execute(select(Post).order_by(Post.created_at.desc()))
    posts = [row[0] for row in result.all()]

    posts_data = []
    for post in posts:
        posts_data.append(
            {
                "id":str(post.id),
                "caption": post.caption ,
                "url": post.url,
                "file_type": post.file_type,
                "file_name": post.file_name,
                "created_at": post.created_at.isoformat()
                # gives timespan format we can actually read 
            }
        )

    return {"post": posts_data}

# post id is string by default but we want the object
@app.delete("/post/{post_id}")
async def delete_post(post_id:str,session: AsuncSession = Depends(get_async_session)):
    try:
        post_uuid = uuid.UUID(post_id)

        result= await session.execute(select(Post).where(Post.id == post_uuid))
        post = result.scalars().first()

        if not post:
            raise HTTPException(status_code=404,detail="Post not found ")

        await session.delete(post)
        await session.commit()

        return {"success":True,"message":"Post deleted successfully"}

    except Exception as e:
        raise HTTPException(status_code=500,detail=str(e))