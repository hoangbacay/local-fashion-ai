"""Framework-independent form and status mapping for the local UI."""

from dataclasses import dataclass
from enum import StrEnum

from local_fashion_ai.backend import BackendError, Color, FashionOptions, Preset
from local_fashion_ai.engines.base import JobStatus


class Language(StrEnum):
    VI = "vi"
    EN = "en"


@dataclass(frozen=True, slots=True)
class Controls:
    generate: bool
    cancel: bool
    download: bool


_STATUS_TEXT = {
    Language.VI: {
        None: "Sẵn sàng",
        JobStatus.PENDING: "Đang chờ",
        JobStatus.RUNNING: "Đang xử lý",
        JobStatus.SUCCEEDED: "Đã xử lý",
        JobStatus.FAILED: "Xử lý thất bại",
        JobStatus.CANCELLED: "Đã hủy",
    },
    Language.EN: {
        None: "Ready",
        JobStatus.PENDING: "Queued",
        JobStatus.RUNNING: "Processing",
        JobStatus.SUCCEEDED: "Processing complete",
        JobStatus.FAILED: "Processing failed",
        JobStatus.CANCELLED: "Cancelled",
    },
}
_UNAVAILABLE = {
    Language.VI: "Chưa xác minh engine, workflow và model",
    Language.EN: "Engine, workflow and model verification pending",
}
_ACTIVE = {JobStatus.PENDING, JobStatus.RUNNING}


def parse_options(preset_key: str, color_key: str, seed_text: str) -> FashionOptions:
    """Accept stable choice keys and the exact text representation of a uint64 seed."""
    if (
        not isinstance(preset_key, str)
        or not isinstance(color_key, str)
        or not isinstance(seed_text, str)
        or not 1 <= len(seed_text) <= 20
        or not seed_text.isascii()
        or not seed_text.isdecimal()
    ):
        raise BackendError("Invalid fashion form selections.")
    try:
        return FashionOptions(Preset[preset_key], Color[color_key], int(seed_text))
    except (KeyError, ValueError):
        raise BackendError("Invalid fashion form selections.") from None


def status_text(language: Language, status: JobStatus | None, *, verified: bool) -> str:
    """Render fixed UI copy. The backend supplies readiness and authoritative job status."""
    if not verified:
        return _UNAVAILABLE[language]
    return _STATUS_TEXT[language][status]


def controls_for(
    status: JobStatus | None,
    *,
    verified: bool = False,
    has_valid_inputs: bool = False,
    has_valid_result: bool = False,
) -> Controls:
    """Disable submission by default and expose download only for a validated result."""
    active = status in _ACTIVE
    return Controls(
        generate=verified and has_valid_inputs and not active,
        cancel=verified and active,
        download=verified and status is JobStatus.SUCCEEDED and has_valid_result,
    )
