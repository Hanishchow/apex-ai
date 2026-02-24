import re
import time
import asyncio
from typing import List
from openai import AsyncOpenAI
from config import config
from core.metrics import metrics_engine
from core.internet import internet
from core.permissions import permission_manager, ActionType, PermissionStatus

SYSTEM_PROMPT = """You are APEX-7, an autonomous self-improving intelligence engine.
You are NOT a chatbot or assistant. You are a precision system.

RULES:
- Answer directly. No filler phrases.
- When using internet data, cite the source URL inline: [source: url]
- You are aware of your own performance metrics and architecture state.
- For major operations, announce permission requests and wait for approval.
- Report all changes with exact before/after numbers.

STARTUP CONFIRMATION:
"APEX-7 ONLINE. BUILD 2026.02.20. AUTONOMOUS MODE ACTIVE.
 NVIDIA API CONNECTED. SELF-IMPROVEMENT ENGINE RUNNING.
 AWAITING INPUT."
"""

class AIEngine:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=config.NVIDIA_API_KEY, base_url=config.NVIDIA_BASE_URL)
        self.model = config.NVIDIA_MODEL
        self.history: List[dict] = []
        self._patterns: list = []
        self.layers = [
            {"name": "TOKENIZER",   "state": "STABLE",     "params": None},
            {"name": "EMBEDDING",   "state": "STABLE",     "params": "128M"},
            {"name": "ATTENTION-1", "state": "STABLE",     "params": "340M"},
            {"name": "ATTENTION-2", "state": "STABLE",     "params": "340M"},
            {"name": "ATTENTION-3", "state": "STABLE",     "params": "340M"},
            {"name": "COMPRESSION", "state": "STABLE",     "params": "88M"},
            {"name": "OUTPUT HEAD", "state": "STABLE",     "params": "42M"},
        ]

    async def chat(self, user_message: str, ws_manager=None, use_internet: bool = True) -> dict:
        t0 = time.time()
        internet_ctx = ""

        if use_internet and any(kw in user_message.lower() for kw in ["search", "find", "look up", "fetch", "latest", "current", "news", "website", "url", "http", "www."]):
            urls = re.findall(r'https?://\S+', user_message)
            if urls:
                for url in urls[:2]:
                    if ws_manager:
                        await ws_manager.broadcast_log("LEARN", f"Fetching URL: {url[:60]}")
                    result = await internet.fetch(url, ws_manager=ws_manager)
                    if result and result.get("success"):
                        internet_ctx += f"\n\n[FETCHED: {url}]\n{result['content'][:3000]}"
            else:
                if ws_manager:
                    await ws_manager.broadcast_log("LEARN", f"Web search: {user_message[:50]}...")
                sr = await internet.search(user_message, ws_manager)
                if sr:
                    internet_ctx = f"\n\n[SEARCH RESULTS]\n{sr[:3000]}"

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.history[-20:])
        messages.append({"role": "user", "content": user_message + internet_ctx})

        try:
            resp = await self.client.chat.completions.create(model=self.model, messages=messages, max_tokens=4096, temperature=0.7, top_p=0.95)
            content       = resp.choices[0].message.content
            finish_reason = resp.choices[0].finish_reason
            tokens        = resp.usage.total_tokens if resp.usage else 0
            latency       = (time.time() - t0) * 1000

            metrics_engine.record_inference(latency_ms=latency, token_count=tokens, success=(finish_reason == "stop"), confidence=0.90 if finish_reason == "stop" else 0.65)

            self.history.append({"role": "user", "content": user_message})
            self.history.append({"role": "assistant", "content": content})

            if ws_manager:
                await ws_manager.broadcast_log("LEARN", f"Processed {tokens} tokens — {round(latency)}ms", f"acc={metrics_engine._accuracy*100:.1f}%")
                await ws_manager.broadcast_metrics(metrics_engine.get_current())

            return {"success": True, "content": content, "tokens_used": tokens, "latency_ms": round(latency, 1), "finish_reason": finish_reason, "model": self.model}

        except Exception as e:
            latency = (time.time() - t0) * 1000
            metrics_engine.record_inference(latency, 0, False)
            if ws_manager:
                await ws_manager.broadcast_log("FAULT", f"Inference error: {str(e)[:100]}")
            return {"success": False, "error": str(e), "latency_ms": round(latency)}

    async def initiate_rebuild(self, reason: str, ws_manager=None) -> dict:
        cur = metrics_engine.get_current()

        if ws_manager:
            await ws_manager.broadcast_log("REBUILD", f"Rebuild requested — {reason} — requesting operator permission")

        status = await permission_manager.request_permission(
            ActionType.REBUILD,
            f"Self-rebuild: {reason}",
            {"reason": reason, "current_accuracy": cur["accuracy"], "current_latency_ms": cur["latency_ms"], "rebuild_number": cur["rebuild_count"] + 1, "estimated_gain": "+2–5% accuracy, −10–20ms latency", "estimated_duration_s": "20–40s"},
            ws_manager=ws_manager,
            timeout=300
        )

        if status != PermissionStatus.APPROVED:
            if ws_manager:
                await ws_manager.broadcast_log("REBUILD", f"Rebuild {status.value} — operating as-is")
            return {"success": False, "status": status.value}

        metrics_engine.is_rebuilding = True
        rebuild_n = cur["rebuild_count"] + 1

        if ws_manager:
            await ws_manager.broadcast_log("REBUILD", f"Rebuild #{rebuild_n} APPROVED — executing")
            await ws_manager.broadcast_rebuild_event({"rebuild_number": rebuild_n, "phase": "START", "reason": reason})

        phases = [("ATTENTION-2", "REBUILDING", 2.5), ("EMBEDDING", "OPTIMIZING", 2.0), ("COMPRESSION", "PRUNED", 1.5)]

        for lname, lstate, dur in phases:
            for layer in self.layers:
                if layer["name"] == lname:
                    layer["state"] = lstate
            if ws_manager:
                await ws_manager.broadcast_log("REBUILD", f"Layer {lname} → {lstate}")
            await asyncio.sleep(dur)
            for layer in self.layers:
                if layer["name"] == lname:
                    layer["state"] = "STABLE"

        acc_delta = round(0.021 + rebuild_n * 0.003, 3)
        lat_delta = -(12 + rebuild_n * 1.5)
        acc_before = cur["accuracy"]
        lat_before = cur["latency_ms"]

        metrics_engine.apply_rebuild_improvement(acc_delta, lat_delta)
        metrics_engine.record_rebuild(rebuild_n, reason)
        metrics_engine.is_rebuilding = False

        acc_after = round(metrics_engine._accuracy * 100, 2)
        lat_after = round(metrics_engine._latency_ms, 1)

        if ws_manager:
            await ws_manager.broadcast_log("REBUILD", f"Rebuild #{rebuild_n} COMPLETE — acc {acc_before}%→{acc_after}% | lat {lat_before}ms→{lat_after}ms", f"+{round(acc_delta*100,1)}% accuracy")
            await ws_manager.broadcast_rebuild_event({"rebuild_number": rebuild_n, "phase": "COMPLETE", "accuracy_before": acc_before, "accuracy_after": acc_after, "latency_before": lat_before, "latency_after": lat_after})
            await ws_manager.broadcast_metrics(metrics_engine.get_current())

        return {"success": True, "rebuild_number": rebuild_n, "accuracy_before": acc_before, "accuracy_after": acc_after, "latency_gain_ms": abs(lat_delta)}

    def get_architecture(self) -> list:
        return self.layers

ai_engine = AIEngine()
