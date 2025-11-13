# Docker Build System for Manus Unified Sandbox

This directory contains the layered Docker build system achieving **< 30 second rebuilds**.

## Quick Start

### First Time Setup (build base images once)
```bash
./docker/build-base-images.sh
```

### Fast Builds (after base images are built)
```bash
./build_fast.sh
```

### Standard Build (slower but self-contained)
```bash
./build_unified_sandbox.sh
```

## Files

- **Dockerfile.unified-sandbox** - Standard self-contained build (~2 min)
- **Dockerfile.fast** - Fast build using pre-built base images (~10-30 sec)
- **docker/** - Base image definitions and build scripts
  - **base-images/system/** - Python + system packages
  - **base-images/chromium/** - Adds Chromium browser
  - **base-images/python-deps/** - Adds Python dependencies
  - **build-base-images.sh** - Script to build all base images

## Performance

| Build Type | Time | When to Use |
|------------|------|-------------|
| Standard build | ~2 minutes | First build or when dependencies change |
| Base images build | ~2 minutes | Once, or when base layers change |
| Fast build | ~10-30 seconds | After base images exist, for code changes |
| Rebuild after script change | ~10 seconds | During development |

## Architecture

The build system uses Docker layer caching with three base images:

```
1. manus-base-system:latest
   └─ Python 3.12
   └─ System packages (bash, git, vim, etc.)
   └─ VNC infrastructure (xvfb, x11vnc, websockify)
   └─ uv package manager

2. manus-base-chromium:latest
   └─ Built from manus-base-system
   └─ Chromium browser (via Playwright)
   └─ Browser dependencies

3. manus-base-python-deps:latest
   └─ Built from manus-base-chromium
   └─ browser-use library
   └─ Common Python packages (flask, fastapi, etc.)

4. manus-unified-sandbox:latest
   └─ Built from manus-base-python-deps
   └─ Startup scripts (what changes most often)
```

## Rebuild Workflow

When you modify different parts:

**Changed startup script only?**
```bash
./build_fast.sh  # ~10 seconds
```

**Changed Python dependencies?**
```bash
# Rebuild from chromium layer up
docker build -f docker/base-images/python-deps/Dockerfile -t manus-base-python-deps:latest .
./build_fast.sh
```

**Changed system packages?**
```bash
# Rebuild all base images
./docker/build-base-images.sh
./build_fast.sh
```

## Tips

- Base images only need to be rebuilt when dependencies change
- Most development changes (scripts, configs) use fast builds
- Use `docker-compose.unified.yml` to run the container
- Layer caching makes builds extremely fast

## Environment Variables

Set these in your shell or `.env` file:

```bash
# Build cache location (optional)
export DOCKER_BUILDKIT=1

# Custom base image tags (optional)
export BASE_TAG=latest
```
