
# 外扩
def warapper(W, H, x1, x2, y1, y2):
    pad_x = int((x2 - x1) * 0.05)
    pad_y = int((y2 - y1) * 0.10)
    x1 = max(0, x1 - pad_x)
    y1 = max(0, y1 - pad_y)
    x2 = min(W, x2 + pad_x)
    y2 = min(H, y2 + pad_y)



# 车牌后处理工具

import re

PROVINCES = "京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼"
PATTERN = re.compile(rf"^[{PROVINCES}][A-Z][A-Z0-9]{{5,6}}$")

def normalize(text: str) -> str:
    text = re.sub(r"[\s·•・.．]", "", text).upper()
    return text[:2] + text[2:].replace("O", "0").replace("I", "1")

def is_valid(text: str) -> bool:
    return bool(PATTERN.match(normalize(text)))



def build_ocr():
    import paddle
    from paddleocr import PaddleOCR

    try:
        if not paddle.is_compiled_with_cuda() or paddle.device.cuda.device_count() == 0:
            raise RuntimeError("GPU unavailable")
        ocr = PaddleOCR(lang="ch", device="gpu", enable_mkldnn=False)
        print("使用 GPU")
        return ocr
    except Exception:
        ocr = PaddleOCR(
            lang="ch",
            device="cpu",
            enable_mkldnn=False,
            engine="paddle_static",
            engine_config={
                "run_mode": "paddle",
                "enable_new_ir": False,
                "cpu_threads": 4,
            },
        )
        print("使用 CPU")
        return ocr
    
