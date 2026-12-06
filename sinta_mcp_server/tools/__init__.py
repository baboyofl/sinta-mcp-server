"""Registrasi tool MCP (efek samping import: tool terdaftar di `mcp`)."""
import json
from typing import Any

from ..errors import InvalidInput
from ..parsers import UNVERIFIED_NOTE

MAX_QUERY = 200
VALID_ACCREDITATIONS = ("S1", "S2", "S3", "S4", "S5", "S6")
MIN_YEAR, MAX_YEAR = 1900, 2100


def dump(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False)


def clean_query(query: str, *, required: bool = True, min_len: int = 2) -> str:
    q = " ".join(query.split())
    if required and len(q) < min_len:
        raise InvalidInput(f"query minimal {min_len} karakter.")
    if len(q) > MAX_QUERY:
        raise InvalidInput(f"query maksimal {MAX_QUERY} karakter.")
    return q


def no_match(**extra: Any) -> dict[str, Any]:
    """Status jujur saat tidak ada elemen yang dikenali (tanpa teks tebakan)."""
    return {
        "status": "tidak_ada_hasil_dikenali",
        "hasil": [],
        "catatan": (
            "Tidak ada hasil yang dikenali. Bisa berarti memang tidak ada kecocokan, atau struktur "
            "halaman SINTA berubah. Jika yakin ada datanya, laporkan di "
            "https://github.com/lightnet19/sinta-mcp-server/issues"
        ),
        **extra,
    }


def ok(hasil: Any, **extra: Any) -> dict[str, Any]:
    return {"status": "ok", **extra, "hasil": hasil, "catatan": UNVERIFIED_NOTE}


from . import authors, journals  # noqa: F401
