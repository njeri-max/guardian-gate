# Step 1: build the web pages.
FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Step 2: the app itself, without the build tools.
FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini ./
COPY migrations/ migrations/
COPY app/ app/
COPY --from=web /web/dist web/dist
COPY scripts/start.sh ./
RUN useradd --no-create-home guardian
USER guardian
CMD ["./start.sh"]
