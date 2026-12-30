FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY LICENSE NOTICE.md SKILL.md README.md /app/
COPY scripts /app/scripts
COPY templates /app/templates

WORKDIR /work
ENTRYPOINT ["python", "/app/scripts/mesh_to_cad.py"]
CMD ["--help"]
