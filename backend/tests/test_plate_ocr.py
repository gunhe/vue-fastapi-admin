import importlib
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import cv2
import numpy as np
from fastapi import FastAPI
from fastapi.testclient import TestClient


class PlateOCRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 只加载待测路由，避免初始化数据库和车牌检测模型。
        package = types.ModuleType("_plate_ocr_tests")
        package.__path__ = [str(Path(__file__).parents[1] / "app/api/plate_recognition")]
        cls.modules = patch.dict(sys.modules, {
            package.__name__: package,
            f"{package.__name__}.tool": Mock(),
        })
        cls.modules.start()
        cls.engine = importlib.import_module(f"{package.__name__}.ocr_engine_paddle")
        router = importlib.import_module(f"{package.__name__}.router")
        cls.app = FastAPI()
        cls.app.include_router(router.plate_router, prefix="/api/v100")

    @classmethod
    def tearDownClass(cls):
        cls.modules.stop()

    def setUp(self):
        self.ocr = Mock()
        self.app.state.ocr = self.ocr
        self.image = np.zeros((32, 64, 3), dtype=np.uint8)
        success, encoded = cv2.imencode(".png", self.image)
        self.assertTrue(success)
        self.image_bytes = encoded.tobytes()

    def test_upload_returns_text_scores_and_numpy_boxes(self):
        box = [[0, 0], [20, 0], [20, 10], [0, 10]]
        self.ocr.predict.return_value = [{
            "rec_texts": ["测试文字", "低置信度"],
            "rec_scores": np.array([0.95, 0.2]),
            "rec_polys": np.array([box, box]),
        }]
        with TestClient(self.app) as client:
            response = client.post("/api/v100/plate/v1/ocr", files={
                "file": ("测试.png", self.image_bytes, "image/png"),
            })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "filename": "测试.png",
            "image_result": {"recognition_result": [
                {"text": "测试文字", "score": 0.95, "box": box},
            ]},
        })
        np.testing.assert_array_equal(self.ocr.predict.call_args.args[0], self.image)

    def test_invalid_upload_returns_400_without_running_ocr(self):
        with TestClient(self.app) as client:
            for content in (b"", b"not an image"):
                with self.subTest(content=content):
                    response = client.post("/api/v100/plate/v1/ocr", files={
                        "file": ("bad.png", content, "image/png"),
                    })
                    self.assertEqual(response.status_code, 400)
        self.ocr.predict.assert_not_called()

    def test_detection_polygons_fallback_and_empty_results(self):
        box = [[0, 0], [20, 0], [20, 10], [0, 10]]
        self.ocr.predict.return_value = [{
            "rec_texts": ["文字"], "rec_scores": [0.9],
            "rec_polys": np.array([]), "dt_polys": [box],
        }]
        self.assertEqual(self.engine.recognize(self.image_bytes, ocr=self.ocr), [
            {"text": "文字", "score": 0.9, "box": box},
        ])
        self.ocr.predict.return_value = [{"rec_texts": [], "rec_scores": [], "rec_polys": np.array([])}]
        self.assertEqual(self.engine.recognize(self.image_bytes, ocr=self.ocr), [])


if __name__ == "__main__":
    unittest.main()
