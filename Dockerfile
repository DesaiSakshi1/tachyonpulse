# One image for both containers: Tachyon needs exactly the same Python in the profiler and in the app it reads.

FROM node:24-slim AS dashboard
WORKDIR /dashboard
COPY dashboard/package.json dashboard/package-lock.json ./
RUN npm ci
COPY dashboard/ ./
RUN npm run build

FROM python:3.15-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY tachyonpulse/ tachyonpulse/
RUN pip install --no-cache-dir -e .
COPY target_app/ target_app/
COPY --from=dashboard /dashboard/dist dashboard/dist
CMD ["python", "-m", "tachyonpulse", "serve", "--host", "0.0.0.0"]
