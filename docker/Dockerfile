# Optional sandbox for Apple Silicon Macs (build from the repository root:
#   docker build -f docker/Dockerfile -t drlnd:qemu .).
# Python and PyTorch run natively (arm64); only the x86_64 Linux Unity build runs
# under qemu-user, because the Mono runtime of Unity 2017 crashes under Rosetta.
FROM --platform=linux/amd64 gcc:14 AS shim
COPY docker/map32.c /map32.c
RUN gcc -O2 -shared -fPIC -o /map32.so /map32.c -ldl

FROM --platform=linux/amd64 debian:trixie-slim AS x86

FROM --platform=linux/arm64 python:3.10-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends qemu-user && rm -rf /var/lib/apt/lists/*
# x86_64 sysroot for qemu-user (the loader symlink must be relative inside the sysroot)
COPY --from=x86 / /x86root
RUN ln -sf ../lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 /x86root/lib64/ld-linux-x86-64.so.2
ENV QEMU_LD_PREFIX=/x86root
# Mono needs MAP_32BIT code memory, which qemu-user ignores: preload a shim that emulates it.
COPY --from=shim /map32.so /x86root/opt/map32.so
RUN printf '#!/bin/sh\nexec qemu-x86_64 -E LD_PRELOAD=/opt/map32.so "$@"\n' > /usr/local/bin/unity-qemu \
 && chmod +x /usr/local/bin/unity-qemu
RUN pip install --no-cache-dir "protobuf==3.20.3" grpcio "numpy<2" pillow matplotlib pytest \
 && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY python /opt/unityagents-src
RUN pip install --no-cache-dir --no-deps /opt/unityagents-src
WORKDIR /work
