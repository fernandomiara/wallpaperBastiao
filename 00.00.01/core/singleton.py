import ctypes
MUTEX_NAME = "Global\\OnePieceWallpaperMutex"

def ensure_single_instance() -> bool:
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, MUTEX_NAME)
    return kernel32.GetLastError() != 183  # 183 = ERROR_ALREADY_EXISTS