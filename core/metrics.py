from datetime import datetime
from collections import deque
from typing import List

class MetricsEngine:
    def __init__(self):
        self._accuracy    = 0.847
        self._latency_ms  = 245.0
        self._confidence  = 0.792
        self._tokens_total    = 0
        self._tokens_today    = 0
        self._api_calls_today = 0
        self._api_calls_month = 0
        self._tokens_today_api = 0
        self._cost_mtd        = 0.0
        self._rebuild_count   = 0
        self._start_time = datetime.utcnow()
        self._history: deque = deque(maxlen=500)
        self._rebuild_events: List[dict] = []
        self._gpu_util    = 0.0
        self._vram_used   = 0.0
        self._gpu_temp    = 0.0
        self._gpu_power   = 0.0
        self.is_learning   = False
        self.is_rebuilding = False

    def record_inference(self, latency_ms: float, token_count: int, success: bool, confidence: float = None):
        self._tokens_total     += token_count
        self._tokens_today     += token_count
        self._tokens_today_api += token_count
        self._api_calls_today  += 1
        self._api_calls_month  += 1
        self._cost_mtd         += (token_count / 1_000_000) * 0.80

        alpha = 0.08
        self._latency_ms = (1 - alpha) * self._latency_ms + alpha * latency_ms
        acc_signal  = 1.0 if success else 0.0
        self._accuracy = (1 - alpha) * self._accuracy + alpha * acc_signal
        self._accuracy = max(0.50, min(0.999, self._accuracy))

        if confidence is not None:
            self._confidence = (1 - alpha) * self._confidence + alpha * confidence

    def apply_rebuild_improvement(self, accuracy_delta: float, latency_delta: float):
        self._accuracy   = min(0.999, self._accuracy + accuracy_delta)
        self._latency_ms = max(50.0, self._latency_ms + latency_delta)
        self._rebuild_count += 1

    def record_rebuild(self, rebuild_number: int, reason: str):
        event = {"rebuild_number": rebuild_number, "reason": reason, "timestamp": datetime.utcnow().isoformat(), "accuracy_at_rebuild": round(self._accuracy * 100, 2)}
        self._rebuild_events.append(event)
        if self._history:
            self._history[-1]["rebuild_event"] = event

    def update_gpu(self, util: float, vram_gb: float, temp: float, power_w: float):
        self._gpu_util  = util
        self._vram_used = vram_gb
        self._gpu_temp  = temp
        self._gpu_power = power_w

    def take_snapshot(self) -> dict:
        snap = {"timestamp": datetime.utcnow().isoformat(), "accuracy": round(self._accuracy * 100, 2), "latency_ms": round(self._latency_ms, 1), "confidence": round(self._confidence * 100, 2), "tokens_total": self._tokens_total, "gpu_util": self._gpu_util, "vram_used_gb": self._vram_used, "rebuild_event": None}
        self._history.append(snap)
        return snap

    def get_current(self) -> dict:
        up    = datetime.utcnow() - self._start_time
        d     = up.days
        h, r  = divmod(up.seconds, 3600)
        m, s  = divmod(r, 60)
        return {"accuracy": round(self._accuracy * 100, 2), "latency_ms": round(self._latency_ms, 1), "confidence": round(self._confidence * 100, 2), "tokens_total": self._tokens_total, "tokens_today": self._tokens_today, "rebuild_count": self._rebuild_count, "api_calls_today": self._api_calls_today, "api_calls_month": self._api_calls_month, "tokens_used_today": self._tokens_today_api, "cost_mtd": round(self._cost_mtd, 2), "gpu_util": self._gpu_util, "vram_used_gb": round(self._vram_used, 1), "gpu_temp": self._gpu_temp, "gpu_power": self._gpu_power, "uptime": f"{d}D {h:02d}:{m:02d}:{s:02d}", "is_learning": self.is_learning, "is_rebuilding": self.is_rebuilding, "status": "REBUILDING" if self.is_rebuilding else "LEARNING" if self.is_learning else "ACTIVE"}

    def get_history(self, limit: int = 200) -> list:
        return list(self._history)[-limit:]

    def get_rebuild_events(self) -> list:
        return self._rebuild_events

metrics_engine = MetricsEngine()
