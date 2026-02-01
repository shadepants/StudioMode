"""
Result caching for complexity analysis.

This module provides file hash-based caching to avoid re-analyzing unchanged files.
"""

import hashlib
import json
import pickle
from pathlib import Path
from typing import Optional, Any
from datetime import datetime, timedelta


class ResultCache:
    """
    File hash-based cache for complexity analysis results.
    
    Caches analysis results keyed by file path and content hash to avoid
    re-analyzing unchanged files.
    """
    
    def __init__(self, cache_dir: str = ".complexity_cache", ttl_hours: int = 24):
        """
        Initialize result cache.
        
        Args:
            cache_dir: Directory to store cache files
            ttl_hours: Time-to-live for cache entries in hours
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)
    
    def _compute_file_hash(self, file_path: str) -> str:
        """
        Compute SHA256 hash of file contents.
        
        Args:
            file_path: Path to file
        
        Returns:
            Hex digest of file hash
        """
        sha256 = hashlib.sha256()
        
        try:
            with open(file_path, 'rb') as f:
                # Read in chunks to handle large files
                for chunk in iter(lambda: f.read(8192), b''):
                    sha256.update(chunk)
            
            return sha256.hexdigest()
        
        except Exception:
            # If we can't hash the file, return empty string to skip caching
            return ""
    
    def _get_cache_key(self, file_path: str, file_hash: str) -> str:
        """
        Generate cache key from file path and hash.
        
        Args:
            file_path: Path to file
            file_hash: Hash of file contents
        
        Returns:
            Cache key string
        """
        # Use hash of path + file hash as cache key
        key_input = f"{file_path}:{file_hash}"
        key_hash = hashlib.md5(key_input.encode()).hexdigest()
        return key_hash
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """
        Get path to cache file.
        
        Args:
            cache_key: Cache key
        
        Returns:
            Path to cache file
        """
        return self.cache_dir / f"{cache_key}.cache"
    
    def get(self, file_path: str) -> Optional[Any]:
        """
        Get cached result for a file.
        
        Args:
            file_path: Path to file
        
        Returns:
            Cached result or None if not found or expired
        """
        # Compute current file hash
        file_hash = self._compute_file_hash(file_path)
        if not file_hash:
            return None
        
        # Get cache key and path
        cache_key = self._get_cache_key(file_path, file_hash)
        cache_path = self._get_cache_path(cache_key)
        
        # Check if cache file exists
        if not cache_path.exists():
            return None
        
        try:
            # Load cache entry
            with open(cache_path, 'rb') as f:
                cache_entry = pickle.load(f)
            
            # Check if expired
            cached_time = cache_entry.get('timestamp')
            if cached_time:
                age = datetime.now() - cached_time
                if age > self.ttl:
                    # Expired - delete cache file
                    cache_path.unlink()
                    return None
            
            # Return cached result
            return cache_entry.get('result')
        
        except Exception:
            # If we can't load the cache, just return None
            return None
    
    def set(self, file_path: str, result: Any):
        """
        Cache result for a file.
        
        Args:
            file_path: Path to file
            result: Result to cache
        """
        # Compute file hash
        file_hash = self._compute_file_hash(file_path)
        if not file_hash:
            return
        
        # Get cache key and path
        cache_key = self._get_cache_key(file_path, file_hash)
        cache_path = self._get_cache_path(cache_key)
        
        try:
            # Create cache entry
            cache_entry = {
                'timestamp': datetime.now(),
                'file_path': file_path,
                'file_hash': file_hash,
                'result': result
            }
            
            # Save to cache file
            with open(cache_path, 'wb') as f:
                pickle.dump(cache_entry, f)
        
        except Exception:
            # If we can't save the cache, just continue
            pass
    
    def invalidate(self, file_path: Optional[str] = None):
        """
        Invalidate cache entries.
        
        Args:
            file_path: Optional specific file to invalidate. If None, clears all cache.
        """
        if file_path:
            # Invalidate specific file - need to find all cache entries for this path
            # This is expensive, so we just compute the current hash and delete that entry
            file_hash = self._compute_file_hash(file_path)
            if file_hash:
                cache_key = self._get_cache_key(file_path, file_hash)
                cache_path = self._get_cache_path(cache_key)
                if cache_path.exists():
                    cache_path.unlink()
        else:
            # Clear all cache
            for cache_file in self.cache_dir.glob("*.cache"):
                cache_file.unlink()
    
    def cleanup_expired(self):
        """Remove all expired cache entries."""
        for cache_file in self.cache_dir.glob("*.cache"):
            try:
                with open(cache_file, 'rb') as f:
                    cache_entry = pickle.load(f)
                
                cached_time = cache_entry.get('timestamp')
                if cached_time:
                    age = datetime.now() - cached_time
                    if age > self.ttl:
                        cache_file.unlink()
            
            except Exception:
                # If we can't read the cache file, delete it
                cache_file.unlink()
    
    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache stats
        """
        cache_files = list(self.cache_dir.glob("*.cache"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        expired_count = 0
        for cache_file in cache_files:
            try:
                with open(cache_file, 'rb') as f:
                    cache_entry = pickle.load(f)
                
                cached_time = cache_entry.get('timestamp')
                if cached_time:
                    age = datetime.now() - cached_time
                    if age > self.ttl:
                        expired_count += 1
            except Exception:
                expired_count += 1
        
        return {
            'total_entries': len(cache_files),
            'expired_entries': expired_count,
            'total_size_bytes': total_size,
            'cache_dir': str(self.cache_dir)
        }
