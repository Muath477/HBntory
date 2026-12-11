FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home appuser
USER appuser
EXPOSE 5000
CMD ["sh", "-c", "python -m app.init_db && flask --app app.main run --host 0.0.0.0 --port 5000"]
