from datetime import datetime, timedelta
from typing import List, Optional, Dict
from .models import Transaction, Receipt, TransactionStatus


class MockDatabase:
    def __init__(self):
        self.transactions: Dict[str, Transaction] = {}
        self.receipts: Dict[str, Receipt] = {}
        self._initialize_sample_data()

    def _initialize_sample_data(self):
        """Initialize database with sample transactions and receipts."""
        base_date = datetime.now() - timedelta(days=30)

        # Transactions without receipts
        pending_transactions = [
            Transaction(
                id="txn_001",
                amount=45.50,
                merchant="Starbucks",
                date=base_date + timedelta(days=1),
                category="Food & Drink",
                status=TransactionStatus.PENDING_RECEIPT
            ),
            Transaction(
                id="txn_002",
                amount=120.00,
                merchant="Office Depot",
                date=base_date + timedelta(days=3),
                category="Office Supplies",
                status=TransactionStatus.PENDING_RECEIPT
            ),
            Transaction(
                id="txn_003",
                amount=85.75,
                merchant="Shell Gas Station",
                date=base_date + timedelta(days=5),
                category="Transportation",
                status=TransactionStatus.PENDING_RECEIPT
            ),
            Transaction(
                id="txn_004",
                amount=250.00,
                merchant="Amazon",
                date=base_date + timedelta(days=7),
                category="Equipment",
                status=TransactionStatus.PENDING_RECEIPT
            ),
            Transaction(
                id="txn_005",
                amount=32.50,
                merchant="Uber",
                date=base_date + timedelta(days=10),
                category="Transportation",
                status=TransactionStatus.PENDING_RECEIPT
            ),
        ]

        # Transactions with receipts uploaded
        uploaded_transactions = [
            Transaction(
                id="txn_006",
                amount=95.00,
                merchant="Best Buy",
                date=base_date + timedelta(days=12),
                category="Electronics",
                status=TransactionStatus.RECEIPT_UPLOADED,
                receipt_id="rcpt_001"
            ),
            Transaction(
                id="txn_007",
                amount=55.25,
                merchant="Target",
                date=base_date + timedelta(days=14),
                category="General Merchandise",
                status=TransactionStatus.RECEIPT_UPLOADED,
                receipt_id="rcpt_002"
            ),
        ]

        # Verified transactions
        verified_transactions = [
            Transaction(
                id="txn_008",
                amount=150.00,
                merchant="Hilton Hotel",
                date=base_date + timedelta(days=16),
                category="Lodging",
                status=TransactionStatus.VERIFIED,
                receipt_id="rcpt_003"
            ),
            Transaction(
                id="txn_009",
                amount=75.50,
                merchant="Delta Airlines",
                date=base_date + timedelta(days=18),
                category="Travel",
                status=TransactionStatus.VERIFIED,
                receipt_id="rcpt_004"
            ),
            Transaction(
                id="txn_010",
                amount=42.00,
                merchant="Panera Bread",
                date=base_date + timedelta(days=20),
                category="Food & Drink",
                status=TransactionStatus.VERIFIED,
                receipt_id="rcpt_005"
            ),
        ]

        # Add all transactions to database
        for txn in pending_transactions + uploaded_transactions + verified_transactions:
            self.transactions[txn.id] = txn

        # Create receipts for uploaded and verified transactions
        receipts = [
            Receipt(
                id="rcpt_001",
                transaction_id="txn_006",
                upload_date=base_date + timedelta(days=13),
                file_url="https://receipts.example.com/rcpt_001.pdf",
                verified=False
            ),
            Receipt(
                id="rcpt_002",
                transaction_id="txn_007",
                upload_date=base_date + timedelta(days=15),
                file_url="https://receipts.example.com/rcpt_002.pdf",
                verified=False
            ),
            Receipt(
                id="rcpt_003",
                transaction_id="txn_008",
                upload_date=base_date + timedelta(days=17),
                file_url="https://receipts.example.com/rcpt_003.pdf",
                verified=True
            ),
            Receipt(
                id="rcpt_004",
                transaction_id="txn_009",
                upload_date=base_date + timedelta(days=19),
                file_url="https://receipts.example.com/rcpt_004.pdf",
                verified=True
            ),
            Receipt(
                id="rcpt_005",
                transaction_id="txn_010",
                upload_date=base_date + timedelta(days=21),
                file_url="https://receipts.example.com/rcpt_005.pdf",
                verified=True
            ),
        ]

        for receipt in receipts:
            self.receipts[receipt.id] = receipt

    def get_transactions_without_receipts(self, user_id: str) -> List[Transaction]:
        """Get all transactions missing receipts for a user."""
        return [
            txn for txn in self.transactions.values()
            if txn.status == TransactionStatus.PENDING_RECEIPT
        ]

    def get_transaction(self, transaction_id: str) -> Optional[Transaction]:
        """Get a specific transaction by ID."""
        return self.transactions.get(transaction_id)

    def get_all_transactions(self, user_id: str) -> List[Transaction]:
        """Get all transactions for a user."""
        return list(self.transactions.values())

    def upload_receipt(self, transaction_id: str, file_url: str) -> Dict[str, str]:
        """Simulate uploading a receipt for a transaction."""
        transaction = self.transactions.get(transaction_id)
        if not transaction:
            return {"status": "error", "message": f"Transaction {transaction_id} not found"}

        if transaction.status != TransactionStatus.PENDING_RECEIPT:
            return {
                "status": "error",
                "message": f"Transaction {transaction_id} already has a receipt"
            }

        # Create new receipt
        receipt_id = f"rcpt_{len(self.receipts) + 1:03d}"
        receipt = Receipt(
            id=receipt_id,
            transaction_id=transaction_id,
            upload_date=datetime.now(),
            file_url=file_url,
            verified=False
        )

        self.receipts[receipt_id] = receipt

        # Update transaction
        transaction.receipt_id = receipt_id
        transaction.status = TransactionStatus.RECEIPT_UPLOADED

        return {
            "status": "success",
            "message": f"Receipt uploaded successfully for transaction {transaction_id}",
            "receipt_id": receipt_id
        }

    def get_account_summary(self, user_id: str) -> Dict:
        """Get account summary with receipt statistics."""
        all_txns = self.get_all_transactions(user_id)
        pending = [t for t in all_txns if t.status == TransactionStatus.PENDING_RECEIPT]
        uploaded = [t for t in all_txns if t.status == TransactionStatus.RECEIPT_UPLOADED]
        verified = [t for t in all_txns if t.status == TransactionStatus.VERIFIED]

        return {
            "total_transactions": len(all_txns),
            "pending_receipts": len(pending),
            "uploaded_receipts": len(uploaded),
            "verified_receipts": len(verified),
            "total_pending_amount": sum(t.amount for t in pending),
            "compliance_rate": (len(verified) / len(all_txns) * 100) if all_txns else 0
        }


# Singleton instance
_db_instance: Optional[MockDatabase] = None


def get_database_instance() -> MockDatabase:
    """Get or create the singleton database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = MockDatabase()
    return _db_instance
