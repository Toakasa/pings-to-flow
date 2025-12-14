FROM python:3.11-slim

# System deps for GeoPandas & Fiona
RUN apt-get update && apt-get install -y \
    gdal-bin libgdal-dev libspatialindex-dev build-essential \
    && rm -rf /var/lib/apt/lists/*

ENV GDAL_DATA=/usr/share/gdal
ENV PROJ_LIB=/usr/share/proj
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

WORKDIR /app

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY . .

# Cloud Run listens on $PORT (default 8080)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
