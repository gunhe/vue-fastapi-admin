import os
import pathlib
import shutil
import time
from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Request,
    UploadFile,
)


from fastapi.responses import FileResponse, JSONResponse
from .tool import process_image, recognize_plates

plate_router = APIRouter(prefix="/plate", tags=["plate"])

UPLOAD_DIR=project_path = pathlib.Path(__file__).parent.parent / "uploads"


@plate_router.get("/downloadfile/{filename}", response_class=FileResponse)
async def download_file(filename: str):
    """下载识别的车牌号文件"""
    file_path = UPLOAD_DIR / "results" / filename
    print(file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"file {filename} not found")
    return FileResponse(path=file_path, filename=filename)


@plate_router.post("/v1/recognition")
async def plate_recognition(request: Request,file: UploadFile = File(...)):
    """上传车牌号并进行识别对应的位置"""
    destination = UPLOAD_DIR / file.filename
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    model = request.app.state.plate_recognition
    process_image_result = process_image(model, destination)
    return {"filename": file.filename, "image_result": process_image_result}


@plate_router.post("/v2/recognition")
async def plate_recognition(request: Request,file: UploadFile = File(...)):
    """上传车牌号并进行识别并返回车牌号的文本"""
    destination = UPLOAD_DIR / file.filename
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    model = request.app.state.plate_recognition
    model_ocr = request.app.state.ocr
    process_image_result = process_image(model, destination)
    process_image_result["recognition_result"] = recognize_plates(
        model_ocr,
        destination,
        process_image_result["detection_result"]["boxes"],
    )
    return {"filename": file.filename, "image_result": process_image_result}