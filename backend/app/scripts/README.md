## PaddleOCR 模型缓存

该目录用于提前下载 PaddleOCR/PaddleX 模型，供识别服务离线启动。

### 启动

要求 Python 3.11+，在当前目录执行：

```bash
python3 -m venv .venv
python3.12 -m venv .venv

source .venv/bin/activate       # Windows：.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python cache_paddlex_models.py
```

首次运行会从 ModelScope 下载模型，默认保存到 `~/.paddlex`。
下载完成后可用下面的命令检查缓存：

```bash
python cache_paddlex_models.py --check
```

需要指定缓存目录或打包迁移时，可使用：

```bash
python cache_paddlex_models.py --dest /data/paddlex
python cache_paddlex_models.py --archive /tmp/paddlex-models.tgz
```

更多参数可执行 `python cache_paddlex_models.py --help` 查看。
