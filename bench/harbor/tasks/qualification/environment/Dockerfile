FROM ubuntu:24.04

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git python3 python3-pip ripgrep \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY fixture/ /app/

RUN git init -q /app \
    && git -C /app config user.email crux@example.invalid \
    && git -C /app config user.name Crux \
    && git -C /app add -A \
    && git -C /app commit -qm "qualification fixture"
