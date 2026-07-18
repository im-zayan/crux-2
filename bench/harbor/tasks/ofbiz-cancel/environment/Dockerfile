FROM ubuntu:24.04

ARG OFBIZ_SHA=2bc6eefafc91857d2de72c968e1b197790f5451d

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git python3 ripgrep \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Fetch the immutable fixture directly into the image. This keeps the public
# repository out of our Git history while ensuring every trial sees the same tree.
RUN git init -q /app \
    && git -C /app remote add origin https://github.com/apache/ofbiz-framework.git \
    && git -C /app fetch --depth=1 origin "${OFBIZ_SHA}" \
    && git -C /app checkout -q --detach FETCH_HEAD \
    && test "$(git -C /app rev-parse HEAD)" = "${OFBIZ_SHA}"
