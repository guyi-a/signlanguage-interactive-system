# Python 3.10 基础镜像
FROM python:3.10-slim

# 配置 apt 使用阿里云镜像源加速并安装系统依赖
# 优化说明：
# 1. 使用阿里云镜像源替代官方源，大幅提升国内下载速度
# 2. 合并 RUN 步骤减少 Docker 层数，提高缓存效率
# 3. 使用 --no-install-recommends 减少不必要的包，加快安装速度
# 4. 安装后立即清理 apt 缓存，减小镜像体积
RUN cp /etc/apt/sources.list /etc/apt/sources.list.bak 2>/dev/null || true && \
    cp /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list.d/debian.sources.bak 2>/dev/null || true && \
    sed -i 's|http://deb.debian.org|https://mirrors.aliyun.com|g' /etc/apt/sources.list 2>/dev/null || true && \
    sed -i 's|http://security.debian.org|https://mirrors.aliyun.com/debian-security|g' /etc/apt/sources.list 2>/dev/null || true && \
    sed -i 's|http://deb.debian.org|https://mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || true && \
    sed -i 's|http://security.debian.org|https://mirrors.aliyun.com/debian-security|g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || true && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        libpq-dev \
        gcc \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 设置工作目录
WORKDIR /app

# 复制依赖文件
COPY requirements.txt ./

# 安装Python依赖（使用清华镜像源加速）
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 复制应用代码
COPY app/ ./app/
COPY knowledge/ ./knowledge/

# 暴露端口
EXPOSE 8001

# 启动命令
CMD ["uvicorn", "app.server:app", "--host", "0.0.0.0", "--port", "8001"]

