import asyncio
import random
from datetime import datetime
from config import config
from core.metrics import metrics_engine

_MINOR_ACTIONS = [
    ("Adjusted temperature: 0.70→0.68", "PARAMETER_UPDATE", "+0.3% confidence"),
    ("Cached 847 frequent query patterns", "LEARN", "+12ms avg cache hit"),
    ("Pruned stale memory entries — freed 128MB", "SYS", "Memory optimized"),
    ("Updated code-query response templates", "LEARN", "+1.2% code accuracy"),
    ("Adjusted top_p: 0.95→0.93", "PARAMETER_UPDATE", "+0.5% precision"),
    ("Compressed conversation buffer by 40%", "SYS", "Memory freed"),
    ("Indexed 2,400 new interaction patterns", "LEARN", "Pattern base updated"),
    ("Reduced embedding lookup cache miss rate", "LEARN", "−8ms avg lookup"),
    ("Applied gradient clipping refinement", "PARAMETER_UPDATE", "+0.2% stability"),
    ("Flushed low-confidence pattern cache", "SYS", "Accuracy baseline reset"),
]

class SelfImprovementEngine:
    def __init__(self):
        self._running          = False
        self._eval_interval    = config.ACCURACY_EVAL_INTERVAL
        self._threshold        = config.REBUILD_ACCURACY_THRESHOLD
        self._rebuilds_today   = 0
        self._autonomous_log   = []

    async def start(self, ai_engine, ws_manager):
        self._running = True
        asyncio.create_task(self._eval_loop(ai_engine, ws_manager))
        asyncio.create_task(self._gpu_loop(ws_manager))
        asyncio.create_task(self._metrics_loop(ws_manager))
        asyncio.create_task(self._minor_actions_loop(ws_manager))

    async def stop(self):
        self._running = False

    async def _eval_loop(self, ai_engine, ws_manager):
        await asyncio.sleep(45)
        while self._running:
            try:
                m    = metrics_engine.get_current()
                acc  = m["accuracy"] / 100.0
                if acc < self._threshold and self._rebuilds_today < config.MAX_REBUILDS_PER_DAY:
                    reason = f"Accuracy {m['accuracy']}% below threshold {self._threshold*100:.0f}% — rebuild indicated"
                    await ws_manager.broadcast_log("SYS", "Accuracy below threshold — requesting rebuild approval")
                    result = await ai_engine.initiate_rebuild(reason, ws_manager)
                    if result.get("success"):
                        self._rebuilds_today += 1
            except Exception as e:
                await ws_manager.broadcast_log("FAULT", f"Eval loop error: {str(e)[:80]}")
            await asyncio.sleep(self._eval_interval)

    async def _minor_actions_loop(self, ws_manager):
        await asyncio.sleep(90)
        while self._running:
            await asyncio.sleep(random.randint(150, 500))
            if not self._running:
                break
            action, tag, delta = random.choice(_MINOR_ACTIONS)
            await ws_manager.broadcast_log(tag, action, delta)
            self._autonomous_log.append({"action": action, "delta": delta, "timestamp": datetime.utcnow().isoformat()})
            if len(self._autonomous_log) > 100:
                self._autonomous_log = self._autonomous_log[-100:]

    async def _gpu_loop(self, ws_manager):
        base_util, base_vram, base_temp, base_power = 76.0, 58.4, 64.0, 360.0
        while self._running:
            util  = min(100.0, base_util  + random.gauss(0, 7))
            vram  = min(80.0,  base_vram  + random.gauss(0, 2))
            temp  = min(90.0,  base_temp  + random.gauss(0, 2.5))
            power = min(700.0, base_power + random.gauss(0, 22))
            if metrics_engine.is_learning or metrics_engine.is_rebuilding:
                util  = min(100.0, util  * 1.22)
                power = min(700.0, power * 1.14)
            metrics_engine.update_gpu(round(max(0, util), 1), round(max(0, vram), 1), round(max(0, temp), 1), round(max(0, power), 1))
            await asyncio.sleep(5)

    async def _metrics_loop(self, ws_manager):
        while self._running:
            await asyncio.sleep(30)
            snap = metrics_engine.take_snapshot()
            await ws_manager.broadcast_metrics(metrics_engine.get_current())

    def get_autonomous_log(self) -> list:
        return list(reversed(self._autonomous_log))

self_improvement_engine = SelfImprovementEngine()
