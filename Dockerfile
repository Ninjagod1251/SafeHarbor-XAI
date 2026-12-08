# The demo in one container: SWI-Prolog, the Flask API and the built
# dashboard, all on port 5001. See "Run the demo in Docker" in README.md.

# 1. Build the React dashboard.
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY app/web/package.json app/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY app/web/ ./
RUN npm run build

# 2. Python and SWI-Prolog; Flask serves the API and the built dashboard.
FROM python:3.12-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends swi-prolog-nox \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=web /web/dist app/web/dist
ENV PYTHONUNBUFFERED=1
EXPOSE 5001
# The API key is not part of the image: pass it at run time
# (docker run -e ANTHROPIC_API_KEY ...). Without it, explanations use the template.
CMD ["flask", "--app", "app/server.py", "run", "--host", "0.0.0.0", "--port", "5001"]
