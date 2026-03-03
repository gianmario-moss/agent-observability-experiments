from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class TransactionStatus(str, Enum):
    PENDING_RECEIPT = "pending_receipt"
    RECEIPT_UPLOADED = "receipt_uploaded"
    VERIFIED = "verified"


class Transaction(BaseModel):
    id: str
    amount: float
    merchant: str
    date: datetime
    category: str
    status: TransactionStatus
    receipt_id: Optional[str] = None


class Receipt(BaseModel):
    id: str
    transaction_id: str
    upload_date: datetime
    file_url: str
    verified: bool = False
