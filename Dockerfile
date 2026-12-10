FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
# Apply migrations, load demo data (skipped if already seeded), then serve.
CMD ["sh", "-c", "flask db upgrade && python seed.py && gunicorn -b 0.0.0.0:8000 -w 2 wsgi:app"]
