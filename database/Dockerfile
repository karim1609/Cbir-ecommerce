FROM postgres:17-alpine AS builder

RUN apk add --no-cache git build-base \
    && sed -i 's/^with_llvm.*/with_llvm = no/' /usr/local/lib/postgresql/pgxs/src/Makefile.global \
    && git clone --branch v0.8.0 --depth 1 https://github.com/pgvector/pgvector.git /tmp/pgvector \
    && cd /tmp/pgvector \
    && make PG_CONFIG=/usr/local/bin/pg_config OPTFLAGS="" with_llvm=no \
    && make PG_CONFIG=/usr/local/bin/pg_config with_llvm=no install

FROM postgres:17-alpine

COPY --from=builder /usr/local/lib/postgresql/vector.so /usr/local/lib/postgresql/
COPY --from=builder /usr/local/share/postgresql/extension/vector* /usr/local/share/postgresql/extension/
