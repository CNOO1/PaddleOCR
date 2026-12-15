# PaddleOCR 免服务器部署（微信云开发 · 云托管）

不买服务器、不装系统，把 PaddleOCR 当容器放进微信云开发「云托管」里，按量计费（新环境有免费额度，有效期 3 个月）。小程序云函数 `stocktake` 只要配一个环境变量 `PADDLEOCR_ENDPOINT` 就能用，**每次识别 0 元**（只算容器运行时间）。

## 一、为什么走云托管

| 方案 | 需不需要服务器 | 说明 |
| --- | --- | --- |
| 腾讯云 OCR API | 不需要 | 0.15 元/次起，2.7 万条 ≈ 3000 元 |
| **PaddleOCR + 云托管（本方案）** | **不需要** | 开源免费，按容器运行时间计费；用的时候才开 |
| 买一台云服务器跑 Docker | 需要 | 一年几百元，还要自己运维 |

## 二、文件

```
ocr-service/
  app.py            # FastAPI 接口：POST /ocr
  requirements.txt
  Dockerfile
```

接口约定（与 `cloudfunctions/stocktake/index.js` 里 `ocrPaddle()` 一致）：

```
POST /ocr
{ "image_url": "https://..." }   或   { "image_base64": "..." }
→ { "text": ["识别到的文本行", ...] }
```

## 三、部署步骤

### 1. 构建镜像（本机，装 Docker Desktop 即可，不需要服务器）

```bash
cd ocr-service
docker build -t paddle-ocr:1.0 .
```

想先在本机验证：

```bash
docker run -d -p 8000:80 --name paddle-ocr paddle-ocr:1.0
curl http://127.0.0.1:8000/health
# 用一张标签照片测试
curl -X POST http://127.0.0.1:8000/ocr -H "Content-Type: application/json" ^
  -d "{\"image_base64\":\"<base64>\"}"
```

### 2. 推到云托管

微信开发者工具 → 顶部「云开发」→ 左侧「云托管」→ 新建服务（名称 `paddle-ocr`）：

- **方式 A（推荐）**：在云托管服务的「部署」里选择镜像方式，先在本机 `docker tag` / `docker push` 到云托管的镜像仓库（控制台「镜像仓库」有推送命令，复制粘贴即可）
- **方式 B**：把 `ocr-service` 推到 Git 仓库（工蜂/GitHub），在云托管里新建「流水线」，用 Dockerfile 自动构建

部署参数建议：

| 项 | 值 |
| --- | --- |
| 端口 | 80 |
| 规格 | 0.5 核 1 GB（识别够用） |
| 最小实例 | **0**（不盘点时不花钱；首次调用冷启动 20~40 秒） |
| 最大实例 | 1~2 |
| 健康检查 | `/health` |

> 盘点当天可在控制台把最小实例临时调到 1（常驻），盘完调回 0。0.5 核 1G 按量约 0.06 元/小时，一个月常驻也就几十元。

### 3. 拿公网地址填进云函数

云托管服务部署好后，控制台会给出「公网访问地址」（形如 `https://paddle-ocr-xxxx.sh.run.tcloudbase.com`）。

云开发控制台 → 云函数 → `stocktake` → 环境变量：

```
PADDLEOCR_ENDPOINT = https://paddle-ocr-xxxx.sh.run.tcloudbase.com/ocr
```

（若在服务里设置了访问令牌，再加 `PADDLEOCR_TOKEN`；不设就不用。）

保存后重新部署 `stocktake`（不需要再装依赖）。

### 4. 验证

开发者工具里进盘点页 → 拍照识码，能返回料号候选即成功；云托管控制台「日志」能看到 `/ocr` 请求。

## 四、成本参考

- 新环境送免费额度（有效期 3 个月）
- 之后按容器运行时间计费：0.5 核 1 GB ≈ 0.06 元/小时
- 按「用的时候才开」模式（最小实例 0），一次盘点 4 人 × 4 小时 ≈ 十几元

## 五、常见问题

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 第一次识别超时 | 最小实例 0，容器冷启动 | 盘点前先在小程序里点一次拍照预热，或把最小实例临时设为 1 |
| 502 / Gateway Timeout | 容器启动慢或内存不足 | 规格改 1 核 2GB；确认健康检查是 `/health` |
| 识别不到文字 | 拍照太远/反光 | 小程序已自动裁剪中间区域，靠近一点绕开反光；或手动输入 |
| 构建失败 | 国内 pip 慢/模型下载失败 | 用阿里云镜像源（Dockerfile 已加 `-i`）；重试一次 |
