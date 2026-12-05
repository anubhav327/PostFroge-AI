import os
from datetime import datetime, timezone
from unittest import result
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException , Path
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field,ConfigDict
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, create_engine, text
from sqlalchemy.orm import Session, DeclarativeBase, sessionmaker
from Itrative_tool import app as graph_app

from dotenv import load_dotenv
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
with engine.connect() as conn:
    version = conn.execute(text("SELECT version()")).scalar()
    print(f"Connected to {version.split(',')[0]}")

SessionLocal = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

class LinkdIn_db(Base):
    __tablename__ = "Linkdin_post"
    id = Column(Integer, primary_key=True, index=True, unique=True)
    topic = Column(String(255), nullable=False)
    draft = Column(Text, nullable=False)
    approved = Column(Boolean, nullable=False)
    attempt = Column(Integer, nullable=False)
    review_feedback = Column(Text,nullable=True,default=" ")

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI(title = "LinkdInPost generetor")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials= True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PostRequest(BaseModel):
    topic :str

class UpdatePostRequest(BaseModel):
    draft: str

@app.get("/")
def serve_html():
    return FileResponse("index.html")

@app.get("/app.js")
def serve_js():
    return FileResponse("app.js")

@app.get("/LinkdInPost")
def LinkdIn():
    return{"status":"ok"}

@app.post("/generate")
def generate (req : PostRequest, db : Session = Depends(get_db)):
   state = {
        "topic": req.topic,
        "messages":[],
        "draft" : " ",
        "review_feedback":" ",
        "is_approved": False,
        "attempt": 0,
   }

   result = graph_app.invoke(state)
   if result is None:
       raise HTTPException(status_code=500,detail="Graph returned nothing")

   record = LinkdIn_db(
        topic=req.topic,
        draft=result["draft"].strip(),
        approved=result["is_approved"],
        attempt=result["attempt"],
        review_feedback=result.get("review_feedback") or result.get("review_feedbeck") or "",
   )

   db.add(record)
   db.commit()
   db.refresh(record)

   return{
        "id": record.id,
        "topic": record.topic,
        "draft": record.draft,
        "approved": record.approved,
        "attempt": record.attempt,
   }


    
@app.get("/posts")
def get_posts(db: Session = Depends(get_db)):
    return db.query(LinkdIn_db).order_by(LinkdIn_db.id.desc()).all()

@app.put("/posts/{post_id}")
def update_post(post_id: int, req: UpdatePostRequest, db: Session = Depends(get_db)):
    post = db.query(LinkdIn_db).filter(LinkdIn_db.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    post.draft = req.draft.strip()
    db.commit()
    db.refresh(post)
    return {"message": "Post updated", "id": post.id, "draft": post.draft}

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(LinkdIn_db).filter(LinkdIn_db.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    db.delete(post)
    db.commit()
    return {"message": f"Post #{post_id} deleted"}