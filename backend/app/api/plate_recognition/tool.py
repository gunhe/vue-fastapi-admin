
import pathlib
import math

import cv2
from ultralytics import YOLO
from plate_recognition.tools import is_valid, normalize
# import torch


# device = 0 if torch.cuda.is_available() else "cpu"
device = "cpu"
project_path = pathlib.Path(__file__).parent.parent
uploads_path = project_path / "uploads"
weights_path = pathlib.Path(__file__).parent / "weights" / "best.pt"


def recognize_plates(model_ocr, image_path, boxes):
    """裁剪原图中的车牌检测框，使用 PaddleOCR 3.x 识别文字。"""
    if not boxes:
        return []

    image = cv2.imread(str(image_path))
    if image is None:
        raise ValueError("无法读取车牌图片")

    height, width = image.shape[:2]
    recognition_results = []
    for box in boxes:
        left = max(0, min(width, math.floor(box[0])))
        top = max(0, min(height, math.floor(box[1])))
        right = max(0, min(width, math.ceil(box[2])))
        bottom = max(0, min(height, math.ceil(box[3])))
        texts = []
        scores = []
        if right > left and bottom > top:
            crop = image[top:bottom, left:right].copy()
            for result in model_ocr.predict(crop):
                texts.extend(result.get("rec_texts", []))
                scores.extend(float(score) for score in result.get("rec_scores", []))
        raw_text = "".join(texts)
        text = normalize(raw_text)
        recognition_results.append({
            "box": box,
            "text": text,
            "raw_text": raw_text,
            "is_valid": is_valid(text),
            "texts": texts,
            "scores": scores,
        })

    return recognition_results


def init_model():
    """
    初始化模型
    """
    return YOLO(weights_path)

def process_image(model, image_path):
    """
    处理图像并进行车牌识别
    """
    image_path = pathlib.Path(image_path)

    model_results = model(str(image_path), device=device)

    if not model_results:
        return {
            "detection_result": {
                "boxes": [],
                "confidences": [],
                "count": 0,
            }
        }

    result = model_results[0]

    boxes = []
    confidences = []

    if result.boxes is not None:
        # 坐标格式：[x1, y1, x2, y2]
        boxes = result.boxes.xyxy.cpu().tolist()

        # 每个检测框的置信度，范围为 0～1
        confidences = result.boxes.conf.cpu().tolist()

    output_dir = uploads_path / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    save_path = output_dir / f"result_{image_path.name}"
    result.save(filename=str(save_path))

    return {
        "detection_result": {
            "boxes": boxes,
            "confidences": confidences,
            "count": len(boxes),
            "path": (
                "http://192.168.0.93:8003/api/plate/downloadfile/"
                f"{save_path.name}"
            ),
        }
    }
