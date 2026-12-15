# 轻量 OCR 服务（免服务器：跑在微信云开发「云托管」容器里）
# 引擎：RapidOCR（PP-OCR 模型的 ONNX 版，开源 Apache-2.0，模型随包自带、无需联网下载）
# 比 PaddlePaddle 完整版小 10 倍、构建快 10 倍、CPU 识别更快，标签料号识别够用。
# 接口与云函数 stocktake 的 PADDLEOCR_ENDPOINT 约定一致：
#   POST /ocr  { "image_url": "https://..." }  或  { "image_base64": "..." }
#   返回       { "text": ["识别出的文本行", ...] }
from fastapi import FastAPI, Request
import base64
import urllib.request

app = FastAPI()

_ocr = None


def get_ocr():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR
        _ocr = RapidOCR()
    return _ocr


@app.get('/health')
def health():
    return {'ok': True}


@app.post('/ocr')
async def ocr(req: Request):
    body = await req.json()
    data = None
    if body.get('image_base64'):
        raw = body['image_base64']
        if ',' in raw[:100]:  # 容错 data:image/jpeg;base64, 前缀
            raw = raw.split(',', 1)[1]
        data = base64.b64decode(raw)
    elif body.get('image_url'):
        with urllib.request.urlopen(body['image_url'], timeout=15) as r:
            data = r.read()
    else:
        return {'error': '需要 image_url 或 image_base64'}

    try:
        result, _elapse = get_ocr()(data)
        texts = [str(item[1]) for item in (result or []) if len(item) >= 2]
        return {'text': texts}
    except Exception as e:
        return {'text': [], 'error': str(e)}
