"""Rate limiter utility for controlling request rates."""

import asyncio
import time
from typing import Optional


class RateLimiter:
    """Rate limiter to control the number of requests per time period."""
    
    def __init__(
        self, 
        requests_per_hour: int = 100,
        requests_per_minute: Optional[int] = None,
        requests_per_second: Optional[int] = None
    ):
        self.requests_per_hour = requests_per_hour
        self.requests_per_minute = requests_per_minute
        self.requests_per_second = requests_per_second
        
        # Track request timestamps
        self.request_times = []
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> None:
        """Acquire permission to make a request."""
        async with self._lock:
            now = time.time()
            
            # Clean old timestamps
            self._clean_old_timestamps(now)
            
            # Check rate limits
            if self.requests_per_second and self._check_second_limit(now):
                await self._wait_for_second_limit(now)
            
            if self.requests_per_minute and self._check_minute_limit(now):
                await self._wait_for_minute_limit(now)
            
            if self._check_hour_limit(now):
                await self._wait_for_hour_limit(now)
            
            # Record this request
            self.request_times.append(now)
    
    def _clean_old_timestamps(self, now: float) -> None:
        """Remove timestamps older than 1 hour."""
        cutoff = now - 3600  # 1 hour ago
        self.request_times = [t for t in self.request_times if t > cutoff]
    
    def _check_second_limit(self, now: float) -> bool:
        """Check if we've exceeded the per-second limit."""
        if not self.requests_per_second:
            return False
        
        cutoff = now - 1  # 1 second ago
        recent_requests = sum(1 for t in self.request_times if t > cutoff)
        return recent_requests >= self.requests_per_second
    
    def _check_minute_limit(self, now: float) -> bool:
        """Check if we've exceeded the per-minute limit."""
        if not self.requests_per_minute:
            return False
        
        cutoff = now - 60  # 1 minute ago
        recent_requests = sum(1 for t in self.request_times if t > cutoff)
        return recent_requests >= self.requests_per_minute
    
    def _check_hour_limit(self, now: float) -> bool:
        """Check if we've exceeded the per-hour limit."""
        cutoff = now - 3600  # 1 hour ago
        recent_requests = sum(1 for t in self.request_times if t > cutoff)
        return recent_requests >= self.requests_per_hour
    
    async def _wait_for_second_limit(self, now: float) -> None:
        """Wait until we can make another request within the second limit."""
        if not self.requests_per_second:
            return
        
        # Find the oldest request within the last second
        cutoff = now - 1
        recent_times = [t for t in self.request_times if t > cutoff]
        
        if recent_times:
            oldest_recent = min(recent_times)
            wait_time = 1 - (now - oldest_recent)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
    
    async def _wait_for_minute_limit(self, now: float) -> None:
        """Wait until we can make another request within the minute limit."""
        if not self.requests_per_minute:
            return
        
        # Find the oldest request within the last minute
        cutoff = now - 60
        recent_times = [t for t in self.request_times if t > cutoff]
        
        if recent_times:
            oldest_recent = min(recent_times)
            wait_time = 60 - (now - oldest_recent)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
    
    async def _wait_for_hour_limit(self, now: float) -> None:
        """Wait until we can make another request within the hour limit."""
        # Find the oldest request within the last hour
        cutoff = now - 3600
        recent_times = [t for t in self.request_times if t > cutoff]
        
        if recent_times:
            oldest_recent = min(recent_times)
            wait_time = 3600 - (now - oldest_recent)
            if wait_time > 0:
                await asyncio.sleep(wait_time)
    
    @property
    def requests_remaining(self) -> int:
        """Get the number of requests remaining in the current hour."""
        now = time.time()
        cutoff = now - 3600  # 1 hour ago
        recent_requests = sum(1 for t in self.request_times if t > cutoff)
        return max(0, self.requests_per_hour - recent_requests)
    
    def reset(self) -> None:
        """Reset the rate limiter."""
        self.request_times.clear()
    
    def get_stats(self) -> dict:
        """Get rate limiter statistics."""
        now = time.time()
        
        # Count requests in different time windows
        last_second = sum(1 for t in self.request_times if t > now - 1)
        last_minute = sum(1 for t in self.request_times if t > now - 60)
        last_hour = sum(1 for t in self.request_times if t > now - 3600)
        
        return {
            "requests_per_second": self.requests_per_second,
            "requests_per_minute": self.requests_per_minute,
            "requests_per_hour": self.requests_per_hour,
            "requests_last_second": last_second,
            "requests_last_minute": last_minute,
            "requests_last_hour": last_hour,
            "requests_remaining": self.requests_remaining
        }
