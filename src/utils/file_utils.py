"""
工具函数模块
"""
import os
from pathlib import Path
from typing import List, Dict, Any
import mimetypes


def detect_file_type(file_path: str) -> str:
    """检测文件类型"""
    ext = Path(file_path).suffix.lower()
    return ext


def scan_folder(folder_path: str) -> Dict[str, List[str]]:
    """
    扫描文件夹，自动分类文件

    Returns:
        {
            "templates": [...],
            "guides": [...],
            "codes": [...],
            "screenshots": [...]
        }
    """
    from src.config import (
        SUPPORTED_DOC_FORMATS,
        SUPPORTED_IMAGE_FORMATS,
        SUPPORTED_CODE_FORMATS
    )

    folder = Path(folder_path)
    result = {
        "templates": [],
        "guides": [],
        "codes": [],
        "screenshots": []
    }

    for file in folder.rglob("*"):
        if not file.is_file():
            continue

        ext = file.suffix.lower()
        name = file.name.lower()

        # 根据文件名和扩展名分类
        if ext in SUPPORTED_IMAGE_FORMATS:
            result["screenshots"].append(str(file))
        elif ext in SUPPORTED_CODE_FORMATS:
            result["codes"].append(str(file))
        elif ext in SUPPORTED_DOC_FORMATS:
            # 通过文件名判断是模板还是指导书
            if "模板" in name or "template" in name:
                result["templates"].append(str(file))
            elif "指导" in name or "guide" in name or "实验" in name:
                result["guides"].append(str(file))
            else:
                # 默认较大的文件是指导书，较小的是模板
                if file.stat().st_size > 100000:  # 100KB
                    result["guides"].append(str(file))
                else:
                    result["templates"].append(str(file))

    return result


def ensure_dir(dir_path: str) -> Path:
    """确保目录存在"""
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_file_content(file_path: str) -> bytes:
    """读取文件内容"""
    with open(file_path, "rb") as f:
        return f.read()
