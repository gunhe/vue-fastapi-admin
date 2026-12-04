# FROM python:3.12-slim-bullseye
FROM python:3.12-slim

WORKDIR /opt/vue-fastapi-admin


ENV TZ=Asia/Shanghai
ENV LANG=zh_CN.UTF-8

# 索引统一在这里指定，不依赖 ENV 继承，避免被覆盖
ARG PIP_INDEX=https://mirrors.aliyun.com/pypi/simple/
ARG PIP_EXTRA=https://pypi.tuna.tsinghua.edu.cn/simple

# apt 源（兼容两种格式）
RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/debian.sources; \
    fi; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g; s|security.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list; \
    fi;

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      libgl1 \
      libglib2.0-0 \
      libsm6 \
      libxext6 \
      libxrender1 \
      libgomp1 \
 && rm -rf /var/lib/apt/lists/*


# ADD ./pymypackages pymypackages
# 这个包比较大，安装时可能会超时，提前下载好缓存层
# 1) 先 CPU 版 torch
# RUN pip install --no-cache-dir --no-deps pymypackages/opencv_contrib_python-4.10.0.84-cp37-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
# RUN pip install --no-cache-dir --no-deps pymypackages/torch-2.5.1+cpu-cp312-cp312-linux_x86_64.whl
# RUN pip install --no-cache-dir --no-deps pymypackages/opencv_python-5.1.0.95-cp37-abi3-manylinux_2_28_x86_64.whl


# RUN pip install --no-cache-dir \
#       --index-url https://download.pytorch.org/whl/cpu \
#       --extra-index-url https://pypi.tuna.tsinghua.edu.cn/simple \
#       torch==2.5.1+cpu torchvision==0.20.1+cpu

# RUN pip install --no-cache-dir --no-deps\
#     pymypackages/paddlepaddle-3.2.0-cp312-cp312-manylinux1_x86_64.whl \
#  && pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r scripts/requirements.txt \
#  && echo "skip model preload"

ADD ./scripts scripts
ADD ./requirements_cpu.txt requirements_cpu.txt
ADD ./requirements.txt requirements.txt

RUN pip install --no-cache-dir -r requirements_cpu.txt

RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt \
 && echo "skip model preload"

RUN python scripts/cache_paddlex_models.py

ADD . .

# RUN pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

EXPOSE 9099

ENTRYPOINT [ "sh", "entrypoint.sh" ]