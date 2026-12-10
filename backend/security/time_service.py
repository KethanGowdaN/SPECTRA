import os
import time


class TimeService:
    def __init__(self, release_at):
        self.release_at = release_at
        self._token = os.urandom(16)

    def token(self, now=None):
        if now is None:
            now = time.time()
        if now < self.release_at:
            raise PermissionError("Too early! Token not released yet.")
        return self._token
