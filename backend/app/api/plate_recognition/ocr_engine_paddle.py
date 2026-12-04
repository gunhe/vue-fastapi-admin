from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)

_ocr = None


def get_ocr():
    """全局单例，避免重复加载模型。"""
    global _ocr
    if _ocr is None:
        from paddleocr import PaddleOCR
        try:
            import paddle
            use_gpu = paddle.is_compiled_with_cuda() and paddle.device.cuda.device_count() > 0
        except Exception:
            use_gpu = False

        _ocr = PaddleOCR(
            lang="ch",
            device="gpu" if use_gpu else "cpu",
            enable_mkldnn=False,      # CPU 想快可以改 True
        )
        logger.info("PaddleOCR 初始化完成，device=%s", "gpu" if use_gpu else "cpu")
    return _ocr


def _as_image(src: str | Path | bytes | np.ndarray) -> np.ndarray:
    """统一转成 BGR ndarray，避免 PaddleOCR 对中文路径/bytes 处理不一致。"""
    if isinstance(src, np.ndarray):
        return src
    if isinstance(src, (bytes, bytearray)):
        arr = np.frombuffer(src, np.uint8)
        if arr.size == 0:
            raise ValueError("上传图片不能为空")
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("无法解码图片字节流")
        return img
    # 中文路径 cv2.imread 会失败，用 imdecode
    data = np.fromfile(str(src), dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"无法读取图片: {src}")
    return img


def recognize(
    src: str | Path | bytes | np.ndarray,
    min_score: float = 0.5,
    *,
    ocr=None,
) -> list[dict[str, Any]]:
    """识别图片文字，返回 [{text, score, box}, ...]"""
    img = _as_image(src)
    if ocr is None:
        ocr = get_ocr()

    result = ocr.predict(img)

    lines: list[dict[str, Any]] = []
    for res in result or []:
        texts = res.get("rec_texts", [])
        scores = res.get("rec_scores", [])
        polys = res.get("rec_polys")
        if polys is None or len(polys) == 0:
            polys = res.get("dt_polys", [])

        for i, text in enumerate(texts):
            score = float(scores[i]) if i < len(scores) else 0.0
            if score < min_score:
                continue
            box = np.asarray(polys[i]).tolist() if i < len(polys) else None
            lines.append({"text": text, "score": score, "box": box})

    return lines


def recognize_text(src) -> str:
    """只要拼接后的纯文本。"""
    return "".join(item["text"] for item in recognize(src))
