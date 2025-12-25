import logging
import os
import cv2

from uuid import uuid4
from fastapi import UploadFile
from config import UPLOAD_DIR, CV_MODEL
from services.startInventory import start_inventory
from ultralytics import YOLO
from pathlib import Path

logger = logging.getLogger(__name__)
_yolo_model = None


def _get_yolo_model():
    global _yolo_model

    if _yolo_model is None:
        _yolo_model = YOLO(CV_MODEL)
        logger.info("YOLO model loaded")

    return _yolo_model


def start_inventory_from_photo(file: UploadFile):
    try:
        file_extension = os.path.splitext(file.filename)[1]
        saved_filename = f"{uuid4()}{file_extension}"
        file_path = Path(os.path.join(UPLOAD_DIR, saved_filename))

        with open(file_path, "wb") as f:
            f.write(file.file.read())

        recognized_products = recognize_products(file_path)

        file_path.unlink(missing_ok=True)

        return start_inventory(recognized_products)
    except Exception as exc:
        logger.exception("start_inventory_from_photo failed")
        return {"status": False, "error": str(exc)}


def recognize_products(image_path: Path):
    model = _get_yolo_model()

    img = cv2.imread(str(image_path))
    results = model.predict(img)

    products_count = {}

    for result in results:
        for box, cls in zip(result.boxes.xyxy, result.boxes.cls):
            class_name = model.names[int(cls)]
            products_count[class_name] = products_count.get(class_name, 0) + 1

    product_list = ", ".join([f"{name} - {count}" for name, count in products_count.items()])
    return product_list
