# PaddleOCR 服务镜像（CPU 版，约 1.2GB）
FROM python:3.10-slim

WORKDIR /app

# OpenCV 运行所需系统库
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libgl1 libgomp1 libsm6 libxext6 libxrender1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple

# 构建时把 PP-OCR 模型下载进镜像，运行期不依赖外网下载
RUN python -c "from paddleocr import PaddleOCR; PaddleOCR(use_angle_cls=False, lang='en', show_log=False)"

COPY app.py .

ENV PORT=80
EXPOSE 80
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "80"]
