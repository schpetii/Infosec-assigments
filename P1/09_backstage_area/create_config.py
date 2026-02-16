from __future__ import annotations

import base64
import json
import os

id_len = 8


def randID():
    rid = os.urandom(id_len)
    return base64.b64encode(rid).decode('utf-8')


gaTicketID = randID()
vipTicketID = randID()
gaScannerID = randID()
vipScannerID = randID()

highs = {
    "id": vipScannerID,
    "allowedIDs": [vipTicketID],
    "high": True
}

lows = {
    "id": gaScannerID,
    "allowedIDs": [gaTicketID],
    "high": False
}

highc = {
    "id": vipTicketID,
    "allowedIDs": [vipScannerID],
    "high": True
}

lowc = {
    "id": gaTicketID,
    "allowedIDs": [gaScannerID],
    "high": False
}

os.makedirs('configs', exist_ok=True)

with open('configs/vipScanner.json', 'w+') as f:
    json.dump(highs, f)

with open('configs/gaScanner.json', 'w+') as f:
    json.dump(lows, f)

with open('configs/vipTicket.json', 'w+') as f:
    json.dump(highc, f)

with open('configs/gaTicket.json', 'w+') as f:
    json.dump(lowc, f)

old_umask = os.umask(0o077)
try:
    os.makedirs('secrets', exist_ok=True)
    with open('secrets/key.key', 'wb+') as f:
        f.write(os.urandom(16))
finally:
    os.umask(old_umask)
