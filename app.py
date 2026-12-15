# PaddleOCR 服务（免服务器：跑在微信云开发「云托管」容器里）
# 接口与小程序云函数 stocktake 的 PADDLEOCR_ENDPOINT 约定一致：
#   POST /ocr  { "image_url": "https://..." }  或  { "image_base64": "..." }
#   返回       { "text": ["识别出的文本行", ...] }
from fastapi import FastAPI, Request
from pydantic import BaseModel
import base64
import urllib.request

app = FastAPI()

_ocr = None


def get_ocr():
    """首次调用时加载模型（镜像构建时已预热下载，运行期不联网）。"""
    global _ocr
    if _ocr is None:
        from paddleocr import PaddleOCR
        _ocr = PaddleOCR(use_angle_cls=False, lang='en', show_log=False)
    return _ocr


def extract_texts(result):
    """兼容 PaddleOCR 2.x / 3.x 两种返回结构，只取文本。"""
    texts = []
    if not result:
        return texts
    for item in result:
        if isinstance(item, dict) and 'rec_texts' in item:
            texts.extend([str(t) for t in (item.get('rec_texts') or [])])
            continue
        try:
            for line in item or []:
                if isinstance(line, (list, tuple)) and len(line) >= 2 and isinstance(line[1], (list, tuple)):
                    texts.append(str(line[1][0]))
        except Exception:
            pass
    return texts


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
        result = get_ocr().ocr(data, cls=False)
        return {'text': extract_texts(result)}
    except Exception as e:  # 失败时也返回文本字段，方便小程序端提示
        return {'text': [], 'error': str(e)}
