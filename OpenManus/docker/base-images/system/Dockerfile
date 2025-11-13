FROM python:3.12-slim

LABEL description="Manus Sandbox - System Base Layer"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system packages (rarely change)
RUN apt-get update && apt-get install -y \
    bash \
    zsh \
    curl \
    wget \
    git \
    vim \
    nano \
    htop \
    net-tools \
    iputils-ping \
    nodejs \
    npm \
    xvfb \
    x11vnc \
    websockify \
    jq \
    tree \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/

# Upgrade pip
RUN python3 -m pip install --upgrade pip setuptools wheel

WORKDIR /workspace
