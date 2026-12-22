import time
from lazytotp.oath import load, totp_generate

secret = "JBSW Y3DP EHPK 3PXP"

load()

try:
    while True:
        now = int(time.time())
        code = totp_generate(secret, now=now)

        remaining = 30 - (now % 30)

        print(
            f"\rTOTP: {code} | Expires in: {remaining:02d}s",
            end="",
            flush=True,
        )

        time.sleep(1)

except KeyboardInterrupt:
    print("\nStopped.")