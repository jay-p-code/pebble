import os
import time
import threading

# ──────────────────────────────────────────────────────
# ROUND ROBIN KEY MANAGER
# ──────────────────────────────────────────────────────
# Strategy: Weighted Round Robin with Cooldown
#
# How it works:
# - Loads up to 6 Gemini keys from secrets
# - Rotates through them in order (round robin)
# - If a key hits 429/503, marks it on cooldown for 1 hour
# - Skips cooled-down keys automatically
# - When all keys are exhausted, shows time until recovery
# - Thread-safe for concurrent users
# ──────────────────────────────────────────────────────

COOLDOWN_SECONDS = 3600  # 1 hour per key after quota hit

class KeyManager:
    def __init__(self):
        self._lock      = threading.Lock()
        self._keys      = self._load_keys()
        self._index     = 0
        self._cooldowns = {}

    def _load_keys(self) -> list:
        keys = []
        # Load GEMINI_API_KEY_1 through GEMINI_API_KEY_6
        for i in range(1, 7):
            k = os.environ.get(f"GEMINI_API_KEY_{i}", "").strip()
            if k:
                keys.append(k)
        # Fallback: single key for backward compatibility
        single = os.environ.get("GEMINI_API_KEY", "").strip()
        if single and single not in keys:
            keys.append(single)
        if not keys:
            raise ValueError(
                "No Gemini API keys found. "
                "Add GEMINI_API_KEY_1 through GEMINI_API_KEY_6 "
                "to your .streamlit/secrets.toml"
            )
        return keys

    def get_key(self) -> str:
        with self._lock:
            now   = time.time()
            total = len(self._keys)
            for attempt in range(total):
                idx = (self._index + attempt) % total
                key = self._keys[idx]
                if now >= self._cooldowns.get(key, 0):
                    self._index = (idx + 1) % total
                    return key
            # All keys exhausted — find soonest recovery
            best = min(self._keys, key=lambda k: self._cooldowns.get(k, 0))
            wait = int(self._cooldowns.get(best, 0) - now)
            raise RuntimeError(
                f"All {total} Gemini API keys are temporarily exhausted. "
                f"Next key available in ~{max(0, wait)} seconds. "
                f"Please try again shortly."
            )

    def mark_exhausted(self, key: str):
        """Mark a key as exhausted after 429 or 503."""
        with self._lock:
            self._cooldowns[key] = time.time() + COOLDOWN_SECONDS

    def available_count(self) -> int:
        """How many keys are currently available."""
        now = time.time()
        return sum(1 for k in self._keys if now >= self._cooldowns.get(k, 0))

    def total_count(self) -> int:
        return len(self._keys)

    def status(self) -> dict:
        now = time.time()
        out = {}
        for i, k in enumerate(self._keys):
            cd = self._cooldowns.get(k, 0)
            out[f"key_{i+1}"] = "available" if now >= cd else f"cooldown {int(cd-now)}s"
        return out


# ── Singleton ──
_manager      = None
_manager_lock = threading.Lock()

def get_manager() -> KeyManager:
    global _manager
    if _manager is None:
        with _manager_lock:
            if _manager is None:
                _manager = KeyManager()
    return _manager