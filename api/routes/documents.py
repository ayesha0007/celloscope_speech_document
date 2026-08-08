"""POST /api/v1/documents/extract"""
from __future__ import annotations

from fastapi import APIRouter, Depends, UploadFile

from api.dependencies import get_extraction_service
from api.schemas.documents import ExtractResponse, LabReportMetaResponse, LabResultResponse
from api.validation import validate_image_upload
from core.config import Settings, get_settings
from services.extraction_service import ExtractionService

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/extract", response_model=ExtractResponse)
async def extract(
    file: UploadFile,
    settings: Settings = Depends(get_settings),
    service: ExtractionService = Depends(get_extraction_service),
) -> ExtractResponse:
    image_bytes = await file.read()
    validate_image_upload(
        file.filename or "", size_bytes=len(image_bytes), max_size_mb=settings.max_upload_size_mb
    )

    outcome = service.extract(image_bytes, file.filename or "upload")
    return ExtractResponse(
        is_lab_report=outcome.is_lab_report,
        provider=outcome.provider,
        meta=LabReportMetaResponse(**outcome.meta.__dict__),
        results=[LabResultResponse(**r.__dict__) for r in outcome.results],
    )