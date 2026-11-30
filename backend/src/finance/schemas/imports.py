from typing import Any

from pydantic import BaseModel


class UploadRequest(BaseModel):
    upload_id: str
    chunk_index: int
    filename: str
    rows: list[dict[str, Any]]


class UploadRowError(BaseModel):
    row: int
    field: str | None
    message: str


class UploadResponse(BaseModel):
    id: int
    status: str
    message: str
    filename: str
    total_rows: int
    imported_rows: int
    failed_rows: int
    duplicate_rows: int
    errors: list[UploadRowError]
