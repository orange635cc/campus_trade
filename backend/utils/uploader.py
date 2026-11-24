import uuid
from pathlib import Path

from flask import current_app

from backend.utils.api_response import BizError, ErrorCode

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def save_image(file_storage):
    if file_storage is None or not file_storage.filename:
        raise BizError(ErrorCode.IMAGE_INVALID, "请选择图片文件")
    filename = file_storage.filename
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BizError(ErrorCode.IMAGE_INVALID, f"图片 {filename} 格式非法，仅支持 JPG/PNG/WebP")
    file_storage.seek(0, 2)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > current_app.config["MAX_IMAGE_SIZE"]:
        raise BizError(ErrorCode.IMAGE_INVALID, f"图片 {filename} 超过 5MB 大小限制")
    upload_dir = Path(current_app.config["UPLOAD_DIR"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    new_name = f"{uuid.uuid4().hex}{ext}"
    target = upload_dir / new_name
    file_storage.save(target)
    return f"/uploads/{new_name}"


def save_images(file_list):
    if not file_list or len(file_list) == 0:
        raise BizError(ErrorCode.IMAGE_INVALID, "请至少上传 1 张图片")
    if len(file_list) > current_app.config["MAX_PRODUCT_IMAGES"]:
        raise BizError(ErrorCode.IMAGE_INVALID, "图片数量不能超过 9 张")
    return [save_image(f) for f in file_list]