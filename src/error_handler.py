"""Error handling helpers."""
import time


def retry(action, attempts=3, delay=2):
    last_error = None
    for _ in range(attempts):
        try:
            return action()
        except Exception as error:
            last_error = error
            time.sleep(delay)
    raise last_error
