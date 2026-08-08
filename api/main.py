"""FastAPI application entrypoint."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from api.errors import ValidationError
from api.routes import documents, transcribe

app = FastAPI(title="Celloscope Speech & Document Extraction", version="0.1.0")

app.include_router(transcribe.router)
app.include_router(documents.router)


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"error": exc.error, "detail": exc.detail})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500, content={"error": "internal_error", "detail": "An unexpected error occurred."}
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}