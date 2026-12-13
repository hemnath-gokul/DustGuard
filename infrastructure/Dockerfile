FROM node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS ui
WORKDIR /src
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af AS uv
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"
RUN useradd --no-create-home --uid 10001 guard

FROM base AS core
ADD --checksum=sha256:61545c17c3120fb7412f896d248b11993af04ec8817aad3649c55b2afb044963 https://bitcoincore.org/bin/bitcoin-core-32.1/bitcoin-32.1-x86_64-linux-gnu.tar.gz /tmp/core.tar.gz
RUN tar xzf /tmp/core.tar.gz --strip-components=2 -C /usr/local/bin bitcoin-32.1/bin/bitcoind bitcoin-32.1/bin/bitcoin-cli && mkdir /chain /auth && chown guard /chain /auth
USER guard
ENTRYPOINT ["bitcoind","-regtest","-datadir=/chain","-disablewallet","-listen=0","-connect=0","-rpcbind=0.0.0.0","-rpcallowip=172.16.0.0/12","-rpcallowip=192.168.0.0/16","-rpccookiefile=/auth/cookie","-printtoconsole=0"]

FROM base AS app
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-cache --no-install-project
COPY alembic.ini .
COPY backend ./backend
COPY --from=ui /src/dist ./frontend/dist
USER guard
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers"]
