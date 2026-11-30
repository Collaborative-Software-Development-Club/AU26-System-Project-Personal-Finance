from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from finance.models.uploadedFiles import ImportJob
from finance.models.uploadedRows import ImportedRow


async def find_job(db: AsyncSession, idempotency_key: str) -> ImportJob | None:
    return await db.scalar(
        select(ImportJob).where(ImportJob.idempotency_key == idempotency_key)
    )


async def add_job(
    db: AsyncSession,
    user_id: int,
    idempotency_key: str,
    filename: str,
    total_rows: int,
) -> ImportJob:
    job = ImportJob(
        user_id=user_id,
        idempotency_key=idempotency_key,
        filename=filename,
        total_rows=total_rows,
        failed_rows=0,
    )
    db.add(job)
    await db.flush()
    return job


async def add_row(db: AsyncSession, row: ImportedRow) -> None:
    db.add(row)
