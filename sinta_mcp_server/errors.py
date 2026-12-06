"""Error tool. Semuanya turunan ToolError sehingga klien MCP menerima isError=true."""
from fastmcp.exceptions import ToolError


class SintaError(ToolError):
    """Dasar semua error server ini."""


class InvalidInput(SintaError):
    """Input pengguna tidak valid atau URL di luar SINTA."""


class NotFound(SintaError):
    """Halaman tidak ada di SINTA (HTTP 404)."""


class UpstreamUnavailable(SintaError):
    """SINTA tidak tersedia, membatasi permintaan, atau koneksi gagal."""


class UpstreamRejected(SintaError):
    """SINTA menolak permintaan (4xx selain 404/429) atau respons tidak layak."""
