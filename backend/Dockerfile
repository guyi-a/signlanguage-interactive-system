# Python 3.10 基础镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 复制依赖文件（从项目根目录）
COPY requirements.txt ./

# 安装Python依赖（最小版本，不包含数据库相关）
RUN pip install --no-cache-dir fastapi uvicorn[standard] python-multipart

# 复制应用代码
COPY backend/ ./backend/

# 暴露端口
EXPOSE 8000

# 启动命令
WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

