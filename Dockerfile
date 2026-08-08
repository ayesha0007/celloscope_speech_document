FROM python:3.11-slim

WORKDIR /app

# INSTALL_REAL=true also pulls in whisper/opencv/tesseract - off by default.
ARG INSTALL_REAL=false

COPY requirements.txt requirements-real.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_REAL" = "true" ]; then pip install --no-cache-dir -r requirements-real.txt; fi

# tesseract-ocr is a system package, only needed for the real OCR adapter.
RUN if [ "$INSTALL_REAL" = "true" ]; then \
      apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
      && rm -rf /var/lib/apt/lists/*; \
    fi

COPY . .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
