"""Fiş okumanın bıraktığı belleği işletim sistemine geri vermek için küçük yardımcılar (yalnız Linux/glibc).

Fiş okurken görüntüler ve model ara sonuçları için yüz MB'larca yer açılıp kapanır. glibc boşalan yeri
çoğu zaman sürece bırakır; okumalar arttıkça süreç büyür ve 512 MB'lık küçük sunucuda sınır aşılır.
glibc olmayan sistemlerde (macOS, Windows, Alpine) bu işlevler hiçbir şey yapmaz.
"""

import ctypes
import ctypes.util
import gc
from functools import lru_cache


@lru_cache(maxsize=1)
def _libc():
    try:
        libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6")
    except OSError:
        return None
    return libc if hasattr(libc, "malloc_trim") and hasattr(libc, "mallopt") else None


def havuzlari_sinirla(sayi: int = 2) -> None:
    """glibc her iş parçacığına ayrı bir bellek havuzu açar; sunucunun iş parçacıkları çoğaldıkça boş yer
    havuzlara dağılır ve geri verilemez. MALLOC_ARENA_MAX ortam değişkeniyle aynı işi görür; sunucu
    açılırken, iş parçacıkları başlamadan çağrılır."""
    libc = _libc()
    if libc is not None:
        libc.mallopt(-8, sayi)  # -8: M_ARENA_MAX


def geri_ver() -> None:
    """Çöpü toplar ve boş belleği işletim sistemine geri verir (malloc_trim)."""
    gc.collect()
    libc = _libc()
    if libc is not None:
        libc.malloc_trim(0)
