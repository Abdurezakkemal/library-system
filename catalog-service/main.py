from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import uvicorn
import threading

from database import get_db, create_tables
from models import Book
from schemas import BookCreate, BookUpdate, Book as BookSchema
from messaging import MessageQueue, handle_book_events

app = FastAPI(title="Catalog Service", version="1.0.0")

# Global message queue instance
mq = MessageQueue()


@app.on_event("startup")
def on_startup():
    create_tables()

    # Start RabbitMQ consumer in background thread
    consumer_thread = threading.Thread(target=start_consumer, daemon=True)
    consumer_thread.start()


def start_consumer():
    """Start the RabbitMQ consumer for book events"""
    try:
        mq.connect()
        # Listen for both borrow and return events
        mq.consume_events('book.*', handle_book_events)
    except Exception as e:
        print(f"Failed to start consumer: {e}")


@app.get("/books", response_model=List[BookSchema])
def get_books(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all books with pagination"""
    books = db.query(Book).offset(skip).limit(limit).all()
    return books


@app.get("/books/{book_id}", response_model=BookSchema)
def get_book(book_id: int, db: Session = Depends(get_db)):
    """Get a specific book by ID"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@app.get("/books/isbn/{isbn}", response_model=BookSchema)
def get_book_by_isbn(isbn: str, db: Session = Depends(get_db)):
    """Get a book by ISBN"""
    book = db.query(Book).filter(Book.isbn == isbn).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@app.get("/books/available/{book_id}")
def check_book_availability(book_id: int, db: Session = Depends(get_db)):
    """Check if a book is available for borrowing"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"available": book.is_available}


@app.post("/books", response_model=BookSchema)
def create_book(book: BookCreate, db: Session = Depends(get_db)):
    """Create a new book"""
    # Check if book with this ISBN already exists
    db_book = db.query(Book).filter(Book.isbn == book.isbn).first()
    if db_book:
        raise HTTPException(status_code=400, detail="Book with this ISBN already exists")

    db_book = Book(
        title=book.title,
        author=book.author,
        isbn=book.isbn,
        description=book.description
    )
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


@app.put("/books/{book_id}", response_model=BookSchema)
def update_book(book_id: int, book_update: BookUpdate, db: Session = Depends(get_db)):
    """Update an existing book"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Check if ISBN is being updated and if it conflicts
    if book_update.isbn and book_update.isbn != book.isbn:
        existing_book = db.query(Book).filter(Book.isbn == book_update.isbn).first()
        if existing_book:
            raise HTTPException(status_code=400, detail="Book with this ISBN already exists")

    # Update fields
    for field, value in book_update.dict(exclude_unset=True).items():
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book


@app.delete("/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    """Delete a book"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    db.delete(book)
    db.commit()
    return {"message": "Book deleted successfully"}


@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "catalog-service"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)

