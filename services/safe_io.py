import os
import uuid
from typing import Optional, Any
from contextlib import contextmanager
import joblib

try:
    from filelock import FileLock, Timeout
    HAS_FILELOCK = True
except ImportError:
    HAS_FILELOCK = False
    import warnings
    warnings.warn(
        "filelock library not installed. Using fallback mechanism without file locking. "
        "Install with: pip install filelock",
        ImportWarning
    )


class SafeModelIO:
    _lock_timeout = 30
    _lock_cache = {}
    
    @classmethod
    def _get_lock_path(cls, file_path: str) -> str:
        return f"{file_path}.lock"
    
    @classmethod
    @contextmanager
    def _acquire_lock(cls, file_path: str, timeout: Optional[int] = None):
        if not HAS_FILELOCK:
            yield
            return
        
        lock_path = cls._get_lock_path(file_path)
        
        if lock_path not in cls._lock_cache:
            os.makedirs(os.path.dirname(lock_path), exist_ok=True)
            cls._lock_cache[lock_path] = FileLock(lock_path, timeout=timeout or cls._lock_timeout)
        
        lock = cls._lock_cache[lock_path]
        try:
            with lock:
                yield
        except Timeout:
            raise RuntimeError(
                f"Failed to acquire lock for {file_path} within {timeout or cls._lock_timeout} seconds"
            )
    
    @classmethod
    def safe_load(cls, file_path: str, timeout: Optional[int] = None) -> Optional[Any]:
        if not os.path.exists(file_path):
            return None
        
        with cls._acquire_lock(file_path, timeout):
            try:
                return joblib.load(file_path)
            except (EOFError, ValueError, KeyError) as e:
                raise RuntimeError(f"Failed to load model from {file_path}: {e}")
    
    @classmethod
    def safe_save(cls, obj: Any, file_path: str, timeout: Optional[int] = None) -> None:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with cls._acquire_lock(file_path, timeout):
            temp_dir = os.path.dirname(file_path)
            temp_file = os.path.join(
                temp_dir,
                f".tmp_{uuid.uuid4().hex}_{os.path.basename(file_path)}"
            )
            
            try:
                joblib.dump(obj, temp_file)
                
                if os.path.exists(file_path):
                    old_file = f"{file_path}.old"
                    if os.path.exists(old_file):
                        os.remove(old_file)
                    os.rename(file_path, old_file)
                
                os.rename(temp_file, file_path)
                
                if os.path.exists(f"{file_path}.old"):
                    try:
                        os.remove(f"{file_path}.old")
                    except:
                        pass
                        
            except Exception as e:
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                    except:
                        pass
                raise RuntimeError(f"Failed to save model to {file_path}: {e}")
