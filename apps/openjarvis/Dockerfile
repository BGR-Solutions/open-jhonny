# infra/openjarvis/Dockerfile
FROM python:3.12-slim AS builder

WORKDIR /app

# Instala o uv para resolver as dependências rapidamente
RUN pip install --no-cache-dir uv

# Instala o pacote oficial do OpenJarvis com os extras do servidor
RUN uv pip install --system "OpenJarvis[server]"

FROM python:3.12-slim

# Copia os binários e bibliotecas instaladas no builder
COPY --from=builder /usr/local /usr/local

WORKDIR /app

# Expõe a porta HTTP padrão do OpenJarvis
EXPOSE 8000

# Ponto de entrada utilizando a CLI oficial do jarvis
ENTRYPOINT ["jarvis"]
CMD ["serve"]