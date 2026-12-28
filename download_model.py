"""One-time download of the hand landmark model (needs internet)."""
import urllib.request

import config

config.MODEL_PATH.parent.mkdir(exist_ok=True)
temp = config.MODEL_PATH.with_suffix(".part")
urllib.request.urlretrieve(config.MODEL_URL, temp)
temp.replace(config.MODEL_PATH)
print(f"Saved {config.MODEL_PATH} ({config.MODEL_PATH.stat().st_size / 1e6:.1f} MB)")
