from typing import Dict
from src.backend.mock_database import get_database_instance


def get_transactions_without_receipts(user_id: str) -> Dict:
    """Get all transactions that are missing receipts for a user.

    Args:
        user_id: The user ID to query transactions for

    Returns:
        Dictionary with list of transactions missing receipts
    """
    db = get_database_instance()
    transactions = db.get_transactions_without_receipts(user_id)

    return {
        "count": len(transactions),
        "transactions": [
            {
                "id": t.id,
                "merchant": t.merchant,
                "amount": f"${t.amount:.2f}",
                "date": t.date.strftime("%Y-%m-%d"),
                "category": t.category
            }
            for t in transactions
        ]
    }


def get_transaction(transaction_id: str) -> Dict:
    """Get detailed information about a specific transaction.

    Args:
        transaction_id: The transaction ID to retrieve

    Returns:
        Dictionary with transaction details or error message
    """
    db = get_database_instance()
    transaction = db.get_transaction(transaction_id)

    if not transaction:
        return {
            "status": "error",
            "message": f"Transaction {transaction_id} not found"
        }

    return {
        "status": "success",
        "transaction": {
            "id": transaction.id,
            "merchant": transaction.merchant,
            "amount": f"${transaction.amount:.2f}",
            "date": transaction.date.strftime("%Y-%m-%d"),
            "category": transaction.category,
            "status": transaction.status.value,
            "receipt_id": transaction.receipt_id
        }
    }


def upload_receipt(transaction_id: str, file_url: str = "simulated_receipt.pdf") -> Dict:
    """Upload a receipt for a transaction.

    Args:
        transaction_id: The transaction ID to attach the receipt to
        file_url: URL or filename of the receipt (optional, defaults to simulation)

    Returns:
        Dictionary with upload status and message
    """
    db = get_database_instance()
    result = db.upload_receipt(transaction_id, file_url)
    return result


def get_account_summary(user_id: str) -> Dict:
    """Get an overview of the user's account and receipt compliance status.

    Args:
        user_id: The user ID to get summary for

    Returns:
        Dictionary with account statistics and compliance information
    """
    db = get_database_instance()
    summary = db.get_account_summary(user_id)

    return {
        "total_transactions": summary["total_transactions"],
        "pending_receipts": summary["pending_receipts"],
        "uploaded_receipts": summary["uploaded_receipts"],
        "verified_receipts": summary["verified_receipts"],
        "total_pending_amount": f"${summary['total_pending_amount']:.2f}",
        "compliance_rate": f"{summary['compliance_rate']:.1f}%"
    }
