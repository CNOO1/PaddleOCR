# 轻量 OCR 服务镜像（RapidOCR / ONNX，约 400MB，构建 3~5 分钟）
FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgl1 libgomp1 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    -i https://mirrors.cloud.tencent.com/pypi/simple \
    --extra-index-url https://mirrors.aliyun.com/pypi/simple

# 构建时预热一次，确保模型加载正常（模型已包含在 wheel 内，不联网下载）
RUN python -c "from rapidocr_onnxruntime import RapidOCR; RapidOCR()"

COPY app.py .

ENV PORT=80
EXPOSE 80
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "80"]
