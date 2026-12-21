"""올린 사진 검사와 변환.

확장자나 Content-Type을 믿지 않고 내용을 열어 확인한다. 화소만 새 JPEG로 옮겨 담으므로
위치(GPS), 기기 정보 같은 부가 정보는 저장되지 않는다(NFR-009).
"""

import io
import warnings
from dataclasses import dataclass

from fastapi import UploadFile
from PIL import Image, ImageCms, ImageOps, UnidentifiedImageError

from app.core.errors import ApiError

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 50_000_000
THUMBNAIL_SIDE = 480
# 원본은 긴 변 2048px까지만 남긴다. 작은 사진은 키우지 않는다(팀 결정, 화면·앨범 PDF에 충분한 크기).
ORIGINAL_SIDE = 2048
_FORMATS = ("JPEG", "PNG", "WEBP")


@dataclass(frozen=True)
class CleanImage:
    original: bytes
    thumbnail: bytes
    width: int
    height: int


def read_upload(file: UploadFile) -> bytes:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ApiError("file_too_large")
    return data


def _to_srgb(image: Image.Image) -> Image.Image:
    """색 정보(ICC)도 지우므로, 색이 달라 보이지 않게 표준 색으로 바꿔 둔다."""
    profile = image.info.get("icc_profile")
    if not profile or image.mode not in {"RGB", "RGBA"}:
        return image
    try:
        source = ImageCms.ImageCmsProfile(io.BytesIO(profile))
        target = ImageCms.createProfile("sRGB")
        return ImageCms.profileToProfile(image, source, target) or image
    except (ImageCms.PyCMSError, OSError):
        return image


def _flatten(image: Image.Image) -> Image.Image:
    """투명한 부분은 흰색으로 채운다(JPEG에는 투명이 없다)."""
    if image.mode in {"RGBA", "LA", "PA"} or "transparency" in image.info:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, "white")
        return Image.alpha_composite(background, rgba).convert("RGB")
    return image.convert("RGB")


def _jpeg(image: Image.Image, quality: int) -> bytes:
    # 원본에서 읽은 info를 넘기지 않도록 화소만 복사한 새 이미지를 저장한다.
    clean = Image.new("RGB", image.size)
    clean.paste(image)
    output = io.BytesIO()
    clean.save(output, "JPEG", quality=quality)
    return output.getvalue()


def clean_image(data: bytes) -> CleanImage:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=_FORMATS) as opened:
                if opened.width * opened.height > MAX_PIXELS:
                    raise ApiError("file_too_large")
                image = _flatten(_to_srgb(ImageOps.exif_transpose(opened)))
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        SyntaxError,
        ValueError,
    ) as exc:
        raise ApiError("unsupported_file_type") from exc
    if max(image.size) > ORIGINAL_SIDE:
        image.thumbnail((ORIGINAL_SIDE, ORIGINAL_SIDE), Image.Resampling.LANCZOS)
    thumbnail = image.copy()
    thumbnail.thumbnail((THUMBNAIL_SIDE, THUMBNAIL_SIDE))
    return CleanImage(
        original=_jpeg(image, 85),
        thumbnail=_jpeg(thumbnail, 80),
        width=image.width,
        height=image.height,
    )
