FROM python:3.13-slim

WORKDIR /app

COPY stdio_mock_server.py /app/stdio_mock_server.py

RUN useradd --system --no-create-home --uid 10001 appuser

USER 10001

ENTRYPOINT ["python", "-u", "/app/stdio_mock_server.py"]