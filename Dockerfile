FROM python:3.11-slim

WORKDIR /app

# 复制代码
COPY router.py server.py config.yaml ./

# 安装依赖
RUN pip install --no-cache-dir -U pip aiohttp pyyaml

# 暴露端口
EXPOSE 30081

# 启动命令
CMD ["python3", "server.py", "30081"]
