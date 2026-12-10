FROM python:3.12-slim
WORKDIR /opt/htr
# Data is preprocessed outside image; runtime imports these libraries.
RUN pip install --no-cache-dir pandas scipy pdfplumber
COPY app ./app
COPY src ./src
RUN useradd --create-home --uid 10001 transit
USER transit
EXPOSE 8765
CMD ["python", "-m", "app.server", "--host", "0.0.0.0", "--port", "8765", "--no-browser"]
