"""SafeHome Rooms, samples, uploads and persisted scan endpoints."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, StringConstraints

from app.mock.scan_samples import SAMPLES
from app.models import Language, Room, Scan, ScanDetail
from app.services.safehome import RoomNotFoundError, SafeHomeService

router = APIRouter(prefix="/api", tags=["safehome"])
MAX_IMAGE_BYTES = 5 * 1024 * 1024
_SAMPLE_DIR = Path(__file__).resolve().parent.parent / "mock" / "samples"

RoomName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class CreateRoomRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: RoomName


class SampleImage(BaseModel):
    id: str
    name: str
    image_url: str


def _image_format(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg", ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", ".png"
    return None


@router.post("/rooms", response_model=Room)
def create_room(body: CreateRoomRequest, request: Request) -> Room:
    senior = request.app.state.repository.get_senior()
    if senior is None:
        raise HTTPException(status_code=404, detail="Demo Senior not found.")
    room = Room(
        id=uuid4(),
        senior_id=senior.id,
        name=body.name,
        created_at=datetime.now(timezone.utc),
    )
    return request.app.state.repository.add_room(room)


@router.get("/rooms", response_model=list[Room])
def list_rooms(request: Request) -> list[Room]:
    return request.app.state.repository.list_rooms()


@router.get("/scan/samples", response_model=list[SampleImage])
def list_samples() -> list[SampleImage]:
    return [
        SampleImage(
            id=sample_id,
            name=sample_id.replace("room_", "").replace("_", " ").title(),
            image_url=f"/api/scan/samples/{sample_id}/image",
        )
        for sample_id in SAMPLES
    ]


@router.get("/scan/samples/{sample_id}/image")
def sample_image(sample_id: str) -> FileResponse:
    if sample_id not in SAMPLES:
        raise HTTPException(status_code=404, detail="Sample image not found.")
    return FileResponse(_SAMPLE_DIR / f"{sample_id}.jpg", media_type="image/jpeg")


@router.post("/rooms/{room_id}/scans", response_model=ScanDetail)
async def create_scan(
    room_id: UUID,
    request: Request,
    file: UploadFile | None = File(default=None),
    sample_id: str | None = Form(default=None),
    lang: Language = Form(default=Language.EN),
    previous_scan_id: UUID | None = Form(default=None),
) -> ScanDetail:
    if (file is None) == (sample_id is None):
        raise HTTPException(
            status_code=400,
            detail="Provide exactly one image file or sample_id.",
        )

    if sample_id is not None:
        if sample_id not in SAMPLES:
            raise HTTPException(status_code=404, detail="Sample image not found.")
        path = _SAMPLE_DIR / f"{sample_id}.jpg"
        image_bytes = path.read_bytes()
        image_path = f"mock://{sample_id}"
    else:
        assert file is not None
        image_bytes = await file.read(MAX_IMAGE_BYTES + 1)
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller.")
        detected = _image_format(image_bytes)
        if detected is None or file.content_type not in {"image/jpeg", "image/png"}:
            raise HTTPException(
                status_code=415,
                detail="Upload a valid JPEG or PNG image.",
            )
        _, suffix = detected
        image_dir = Path(request.app.state.settings.image_dir)
        image_dir.mkdir(parents=True, exist_ok=True)
        stored = image_dir / f"{uuid4()}{suffix}"
        stored.write_bytes(image_bytes)
        image_path = str(stored.resolve())

    service = SafeHomeService(
        request.app.state.repository,
        request.app.state.settings,
        getattr(request.app.state, "scan_analyzer", None),
    )
    try:
        result = service.analyze(
            room_id=room_id,
            image_bytes=image_bytes,
            image_path=image_path,
            language=lang,
            sample_id=sample_id,
            previous_scan_id=previous_scan_id,
        )
    except RoomNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    request.app.state.ai_adapter.record_source(result.source.kind.value)
    return result


@router.get("/rooms/{room_id}/scans", response_model=list[Scan])
def list_room_scans(room_id: UUID, request: Request) -> list[Scan]:
    if request.app.state.repository.get_room(room_id) is None:
        raise HTTPException(status_code=404, detail="Room not found.")
    return request.app.state.repository.list_room_scans(room_id)


@router.get("/scans/{scan_id}", response_model=ScanDetail)
def get_scan(scan_id: UUID, request: Request) -> ScanDetail:
    scan = request.app.state.repository.get_scan(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    return scan


@router.get("/scans/{scan_id}/image")
def scan_image(scan_id: UUID, request: Request) -> FileResponse:
    scan = request.app.state.repository.get_scan(scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found.")
    if scan.image_path.startswith("mock://"):
        sample_id = scan.image_path.removeprefix("mock://")
        if sample_id not in SAMPLES:
            raise HTTPException(status_code=404, detail="Sample image not found.")
        return FileResponse(_SAMPLE_DIR / f"{sample_id}.jpg", media_type="image/jpeg")
    path = Path(scan.image_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Scan image not found.")
    media_type = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return FileResponse(path, media_type=media_type)
