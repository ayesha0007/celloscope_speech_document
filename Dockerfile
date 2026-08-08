FROM python:3.11-slim

WORKDIR /app

# INSTALL_REAL=true pulls in whisper/opencv/tesseract for the real
# adapters. Left false by default so `docker compose up` (no override)
# never downloads these - see docker-compose.real.yml for the opt-in path.
ARG INSTALL_REAL=false

COPY requirements.txt requirements-real.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_REAL" = "true" ]; then pip install --no-cache-dir -r requirements-real.txt; fi

# tesseract-ocr is a system binary, not a pip package - only needed
# when the real OCR adapter is selected.
RUN if [ "$INSTALL_REAL" = "true" ]; then \
      apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
      && rm -rf /var/lib/apt/lists/*; \
    fi

COPY . .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]