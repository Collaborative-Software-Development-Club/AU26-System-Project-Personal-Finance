from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from finance.api.dependencies import get_current_user
from finance.db.session import get_db
from finance.models.user import User
from finance.schemas.imports import UploadRequest, UploadResponse
from finance.services import imports as imports_service

router = APIRouter(tags=["imports"])


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    body: UploadRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    idempotency_key: str = Header(...),
) -> UploadResponse:
    result = await imports_service.upload(
        db,
        user.id,
        idempotency_key,
        body.filename,
        body.rows,
    )
    return UploadResponse(
        id=result.job_id,
        status=result.status,
        message=result.message,
        filename=result.filename,
        total_rows=result.total_rows,
        imported_rows=result.imported_rows,
        failed_rows=result.failed_rows,
        duplicate_rows=result.duplicate_rows,
        errors=result.errors,
    )
