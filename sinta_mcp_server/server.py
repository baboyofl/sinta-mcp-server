"""
SINTA MCP Server — cek skor dan profil peneliti Indonesia.
Sumber data: sinta.kemdiktisaintek.go.id
"""
from . import tools  # noqa: F401  (mendaftarkan tool)
from .app import READ_ONLY, mcp
from .config import ALLOWED_HOST, BASE
from .http import USER_AGENT
from .urlguard import resolve_sinta_url

__all__ = ["ALLOWED_HOST", "BASE", "READ_ONLY", "USER_AGENT", "main", "mcp", "resolve_sinta_url"]


def main() -> None:
    """Jalankan server MCP lewat stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
