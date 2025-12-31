from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
import uvicorn

from database import get_db, create_tables
from models import Borrowing
from schemas import BorrowingCreate, BorrowingReturn, Borrowing as BorrowingSchema, BorrowRequest
from messaging import MessageQueue
from service_client import ServiceClient

app = FastAPI(title="Borrowing Service", version="1.0.0")

# Global instances
mq = MessageQueue()
service_client = ServiceClient()


@app.on_event("startup")
def on_startup():
    create_tables()


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "borrowing-service"}


@app.get("/", response_model=List[BorrowingSchema])
def get_borrowings(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all borrowing records with pagination"""
    borrowings = db.query(Borrowing).offset(skip).limit(limit).all()
    return borrowings


@app.get("/user/{user_id}", response_model=List[BorrowingSchema])
def get_user_borrowings(user_id: int, db: Session = Depends(get_db)):
    """Get all borrowing records for a specific user"""
    borrowings = db.query(Borrowing).filter(Borrowing.user_id == user_id).all()
    return borrowings


@app.get("/book/{book_id}", response_model=List[BorrowingSchema])
def get_book_borrowings(book_id: int, db: Session = Depends(get_db)):
    """Get all borrowing records for a specific book"""
    borrowings = db.query(Borrowing).filter(Borrowing.book_id == book_id).all()
    return borrowings


@app.get("/active/user/{user_id}", response_model=List[BorrowingSchema])
def get_active_user_borrowings(user_id: int, db: Session = Depends(get_db)):
    """Get active borrowing records for a specific user"""
    borrowings = db.query(Borrowing).filter(
        Borrowing.user_id == user_id,
        Borrowing.is_active == True
    ).all()
    return borrowings


@app.get("/{borrowing_id}", response_model=BorrowingSchema)
def get_borrowing(borrowing_id: int, db: Session = Depends(get_db)):
    """Get a specific borrowing record by ID"""
    borrowing = db.query(Borrowing).filter(Borrowing.id == borrowing_id).first()
    if not borrowing:
        raise HTTPException(status_code=404, detail="Borrowing record not found")
    return borrowing


@app.post("/borrow", response_model=BorrowingSchema)
async def borrow_book(request: BorrowRequest, db: Session = Depends(get_db)):
    """
    Borrow a book - orchestrates the entire borrowing process:
    1. Verify user exists
    2. Verify book is available
    3. Create borrowing record
    4. Publish book.borrowed event
    """
    try:
        # Step 1: Verify user exists
        await service_client.verify_user_exists(request.user_id)

        # Step 2: Verify book is available
        is_available = await service_client.verify_book_available(request.book_id)
        if not is_available:
            raise HTTPException(status_code=400, detail="Book is not available for borrowing")

        # Step 3: Check if user already has this book borrowed
        existing_borrowing = db.query(Borrowing).filter(
            Borrowing.user_id == request.user_id,
            Borrowing.book_id == request.book_id,
            Borrowing.is_active == True
        ).first()

        if existing_borrowing:
            raise HTTPException(status_code=400, detail="User already has this book borrowed")

        # Step 4: Create borrowing record
        db_borrowing = Borrowing(
            user_id=request.user_id,
            book_id=request.book_id,
            is_active=True
        )
        db.add(db_borrowing)
        db.commit()
        db.refresh(db_borrowing)

        # Step 5: Publish event to RabbitMQ
        event_message = {
            "borrowing_id": db_borrowing.id,
            "user_id": request.user_id,
            "book_id": request.book_id,
            "timestamp": db_borrowing.borrowed_at.isoformat()
        }
        mq.publish_event('book.borrowed', event_message)

        return db_borrowing

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Borrowing failed: {str(e)}")


@app.post("/return/{borrowing_id}", response_model=BorrowingSchema)
def return_book(borrowing_id: int, db: Session = Depends(get_db)):
    """
    Return a borrowed book:
    1. Find active borrowing record
    2. Mark as returned
    3. Publish book.returned event
    """
    try:
        # Step 1: Find the active borrowing record
        borrowing = db.query(Borrowing).filter(
            Borrowing.id == borrowing_id,
            Borrowing.is_active == True
        ).first()

        if not borrowing:
            raise HTTPException(status_code=404, detail="Active borrowing record not found")

        # Step 2: Mark as returned
        borrowing.is_active = False
        borrowing.returned_at = db.query(func.now()).scalar()
        db.commit()
        db.refresh(borrowing)

        # Step 3: Publish event to RabbitMQ
        event_message = {
            "borrowing_id": borrowing.id,
            "user_id": borrowing.user_id,
            "book_id": borrowing.book_id,
            "timestamp": borrowing.returned_at.isoformat()
        }
        mq.publish_event('book.returned', event_message)

        return borrowing

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Return failed: {str(e)}")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8003)

