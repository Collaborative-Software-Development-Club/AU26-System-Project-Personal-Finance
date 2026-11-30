from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.uploadedRows import ImportedRow
from finance.repositories import imports as imports_repository
from finance.repositories import transactions as transactions_repository
from finance.schemas.imports import UploadRowError


class CompletedImport:
    def __init__(
        self,
        job_id: int,
        status: str,
        message: str,
        filename: str,
        total_rows: int,
        imported_rows: int,
        failed_rows: int,
        duplicate_rows: int,
        errors: list[UploadRowError],
    ) -> None:
        self.job_id = job_id
        self.status = status
        self.message = message
        self.filename = filename
        self.total_rows = total_rows
        self.imported_rows = imported_rows
        self.failed_rows = failed_rows
        self.duplicate_rows = duplicate_rows
        self.errors = errors


async def upload(
    db: AsyncSession,
    user_id: int,
    idempotency_key: str,
    filename: str,
    rows: list[dict[str, Any]],
) -> CompletedImport:
    existing = await imports_repository.find_job(db, idempotency_key)
    if existing is not None:
        return CompletedImport(
            existing.id,
            existing.status,
            "This import was already saved.",
            existing.filename,
            existing.total_rows,
            existing.imported_rows,
            existing.failed_rows,
            existing.duplicate_rows,
            [],
        )

    job = await imports_repository.add_job(
        db,
        user_id,
        idempotency_key,
        filename,
        len(rows),
    )
    row_errors: list[UploadRowError] = []

    for row_index, row_data in enumerate(rows, start=1):
        raw_date = str(row_data.get("date") or "").strip()
        raw_amount = str(row_data.get("amount") or "").strip()
        raw_description = str(row_data.get("description") or "").strip()
        raw_category = row_data.get("category")
        parsed_date: date | None = None
        parsed_amount: Decimal | None = None

        try:
            if not raw_date or not raw_amount or not raw_description:
                raise ValueError("date, amount, and description are required")

            parsed_date = date.fromisoformat(raw_date)
            parsed_amount = Decimal(raw_amount)
            account_id = row_data.get("account_id")
            if not isinstance(account_id, int):
                raise ValueError("account_id is required")
            status = "raw"
            error_message = None
            transaction_key = f"{idempotency_key}:{row_index}"

            existing_transaction = (
                await transactions_repository.find_by_idempotency_key(
                    db,
                    transaction_key,
                )
            )
            if existing_transaction is not None:
                job.duplicate_rows += 1
                status = "duplicate"
            else:
                category = None if raw_category in (None, "") else str(raw_category)
                await transactions_repository.add(
                    db,
                    transaction_key,
                    account_id,
                    parsed_amount,
                    raw_description,
                    category,
                    parsed_date,
                    datetime.now(),
                )
        except (ValueError, InvalidOperation) as exc:
            parsed_date = None
            parsed_amount = None
            status = "failed"
            job.failed_rows += 1
            error_message = str(exc)
            row_errors.append(
                UploadRowError(row=row_index, field=None, message=str(exc)),
            )

        raw_category_text = None
        if raw_category not in (None, ""):
            raw_category_text = str(raw_category)
        await imports_repository.add_row(
            db,
            ImportedRow(
                job=job,
                raw_date=raw_date,
                raw_amount=raw_amount,
                raw_description=raw_description,
                raw_category=raw_category_text,
                parsed_date=parsed_date,
                parsed_amount=parsed_amount,
                account_id=row_data.get("account_id"),
                category=None,
                row_index=row_index,
                status=status,
                error_message=error_message,
            ),
        )

    job.status = "completed" if job.failed_rows == 0 else "partial"
    job.imported_rows = job.total_rows - job.failed_rows - job.duplicate_rows
    await db.commit()
    return CompletedImport(
        job.id,
        job.status,
        f"Imported {job.imported_rows} of {job.total_rows} rows",
        job.filename,
        job.total_rows,
        job.imported_rows,
        job.failed_rows,
        job.duplicate_rows,
        row_errors,
    )
