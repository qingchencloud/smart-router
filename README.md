# SmartRouter

智能 LLM 路由代理 — 根据请求内容自动选择最合适（最便宜）的模型，完整支持 OpenAI API 协议。

## 特性

- **透明代理**：完整透传 OpenAI `/v1/chat/completions` 协议，只替换 model 字段
- **Tool Calling**：完整支持 tools / tool_choice / tool_calls 透传
- **流式响应**：SSE (Server-Sent Events) 逐 chunk 透传
- **多轮对话**：messages 数组完整转发，不丢失上下文
- **智能路由**：基于关键词分析自动选择 tier（simple / medium / complex / reasoning）
- **异步高并发**：基于 aiohttp，支持并发请求
- **零侵入**：不修改请求体（除 model）和响应体，上游返回什么就返回什么

## 原理

```
客户端请求 → SmartRouter 分析内容 → 选择最便宜的模型 → 透传到上游 API → 原样返回响应
```

### Tier 路由规则

| Tier | 触发条件 | 默认模型 |
|------|----------|----------|
| simple | 问候、简单问答 | MiniMax-M2.5 |
| medium | 普通对话、多步骤 | MiniMax-M2.5 |
| complex | 代码、创意写作、长文本 | MiniMax-M2.5 |
| reasoning | 数学推理、逻辑证明 | SSY-DeepSeek-V3.2 |
| premium | 手动指定 smart-premium | claude-opus-4-6 |

> 模型列表可在 `router.py` 的 `MODELS` 字典中自定义。

## 快速开始

### Docker（推荐）

```bash
# 1. 克隆项目
git clone https://github.com/qingchencloud/smart-router.git
cd smart-router

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的上游 API 地址和密钥

# 3. 启动
docker compose up -d

# 4. 测试
curl http://localhost:30081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"auto","messages":[{"role":"user","content":"你好"}]}'
```

### 本地运行

```bash
# 安装依赖
pip install aiohttp

# 配置环境变量
export NEW_API_URL="http://127.0.0.1:30080/v1/chat/completions"
export NEW_API_KEY="sk-your-api-key"

# 启动
python server.py
```

## API

### POST /v1/chat/completions

完全兼容 OpenAI Chat Completions API。所有参数原样透传。

**特殊 model 值：**

| model | 行为 |
|-------|------|
| `auto` / `smart-auto` | 根据内容自动选择最便宜的模型 |
| `smart-premium` | 使用 claude-opus-4-6 |
| 其他已知模型名 | 直接使用该模型 |

**示例 — 自动路由：**

```bash
curl -X POST http://localhost:30081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "写一个快排算法"}],
    "max_tokens": 2048
  }'
```

**示例 — Tool Calling：**

```bash
curl -X POST http://localhost:30081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "北京现在几点？"}],
    "tools": [{
      "type": "function",
      "function": {
        "name": "get_time",
        "description": "获取城市当前时间",
        "parameters": {
          "type": "object",
          "properties": {"city": {"type": "string"}},
          "required": ["city"]
        }
      }
    }],
    "tool_choice": "auto"
  }'
```

**示例 — 流式响应：**

```bash
curl -X POST http://localhost:30081/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "auto",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": true
  }'
```

### GET /v1/models

返回可用模型列表（OpenAI 格式）。

### POST /route

查看路由决策（调试用）：

```bash
curl -X POST http://localhost:30081/route \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "证明勾股定理"}]}'
```

### GET /

服务状态信息。

## 配置

### 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `NEW_API_URL` | 上游 OpenAI 兼容 API 地址 | `http://127.0.0.1:30080/v1/chat/completions` |
| `NEW_API_KEY` | 上游 API 密钥 | （空，必填） |
| `SMART_ROUTER_PORT` | 服务端口（docker-compose 用） | `30081` |

### 自定义模型

编辑 `router.py` 中的 `MODELS` 字典：

```python
MODELS = {
    "simple": ["your-cheap-model"],
    "medium": ["your-medium-model"],
    "complex": ["your-strong-model"],
    "reasoning": ["your-reasoning-model"],
    "premium": ["your-premium-model"],
}
```

每个 tier 的第一个模型为默认选择。

## 响应头

SmartRouter 在响应中添加 `X-SmartRouter-Model` 头，标识实际使用的模型：

```
X-SmartRouter-Model: MiniMax-M2.5
```

## 架构

```
SmartRouter/
├── server.py          # aiohttp 异步透明代理服务
├── router.py          # 路由决策模块（纯逻辑，无网络）
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## License

MIT
