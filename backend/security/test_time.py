import time
from time_service import TimeService

service = TimeService(release_at=time.time() + 5)

try:
    service.token()
    print("BAD: token given too early")
except PermissionError:
    print("OK: too early, token refused")

print("Waiting 6 seconds...")
time.sleep(6)

token = service.token()
print("OK: token released after T:", token.hex())
