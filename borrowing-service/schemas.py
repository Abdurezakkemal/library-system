from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class BorrowingBase(BaseModel):
    user_id: int
    book_id: int


class BorrowingCreate(BorrowingBase):
    pass


class BorrowingReturn(BaseModel):
    pass


class Borrowing(BorrowingBase):
    id: int
    borrowed_at: datetime
    returned_at: Optional[datetime] = None
    is_active: bool

    class Config:
        from_attributes = True


class BorrowRequest(BaseModel):
    user_id: int
    book_id: int

