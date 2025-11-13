ARG BASE_TAG=latest
FROM manus-base-chromium:${BASE_TAG}

LABEL description="Manus Sandbox - Python Dependencies Layer"

# Install browser-use (the key library!)
RUN pip install --no-cache-dir browser-use~=0.1.40

# Install common Python packages for development
RUN pip install --no-cache-dir \
    flask \
    fastapi \
    uvicorn \
    requests \
    beautifulsoup4 \
    pandas \
    numpy
