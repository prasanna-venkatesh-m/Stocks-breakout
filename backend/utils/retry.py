import asyncio
import functools
import logging
import time
from typing import Callable, Tuple, Type, Union

logger = logging.getLogger(__name__)


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    logger_name: str = __name__,
):
    """
    Synchronous retry decorator with exponential backoff.

    Args:
        max_attempts: Maximum number of attempts (including the first call).
        delay: Initial wait in seconds between retries.
        backoff: Multiply delay by this factor after each failure.
        exceptions: Tuple of exception types to catch and retry on.
        logger_name: Logger to use for warning messages.
    """
    _logger = logging.getLogger(logger_name)

    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_delay = delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == max_attempts:
                        _logger.error(
                            "Function %s failed after %d attempts: %s",
                            func.__name__, max_attempts, exc,
                        )
                        raise
                    _logger.warning(
                        "Function %s attempt %d/%d failed: %s. Retrying in %.1fs…",
                        func.__name__, attempt, max_attempts, exc, current_delay,
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff

        return wrapper

    return decorator


def async_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    logger_name: str = __name__,
):
    """
    Async retry decorator with exponential backoff.

    Args:
        max_attempts: Maximum number of attempts (including the first call).
        delay: Initial wait in seconds between retries.
        backoff: Multiply delay by this factor after each failure.
        exceptions: Tuple of exception types to catch and retry on.
        logger_name: Logger to use for warning messages.
    """
    _logger = logging.getLogger(logger_name)

    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            current_delay = delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == max_attempts:
                        _logger.error(
                            "Async function %s failed after %d attempts: %s",
                            func.__name__, max_attempts, exc,
                        )
                        raise
                    _logger.warning(
                        "Async function %s attempt %d/%d failed: %s. Retrying in %.1fs…",
                        func.__name__, attempt, max_attempts, exc, current_delay,
                    )
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff

        return wrapper

    return decorator
