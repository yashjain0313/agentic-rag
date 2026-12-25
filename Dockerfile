FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .

# Install CPU-only PyTorch
RUN pip install --no-cache-dir --timeout 1000 \
    torch --index-url https://download.pytorch.org/whl/cpu

# Install remaining dependencies
RUN pip install --no-cache-dir --timeout 1000 --retries 10 \
    -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]