"""Base Organ — 12-factor LLM-driven agent foundation."""
from __future__ import annotations
import asyncio, time, uuid, logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, List, Optional

class OrganState(Enum):
    IDLE = auto(); RUNNING = auto(); WAITING = auto(); FAILED = auto(); STOPPED = auto()

@dataclass(frozen=True)
class OrganEnv:
    llm_model: str = "qwen/qwen3-235b-a22b:free"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 4096
    api_endpoint: str = "https://openrouter.ai/api/v1"
    api_key: str = ""
    log_level: str = "INFO"
    max_retries: int = 3
    timeout_seconds: float = 120.0
    sandbox_enabled: bool = True
    promotion_threshold: float = 0.85

@dataclass
class OrganContext:
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    env: OrganEnv = field(default_factory=OrganEnv)
    state: OrganState = OrganState.IDLE
    history: List = field(default_factory=list)
    artifacts: dict = field(default_factory=dict)
    errors: List = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    trace: List = field(default_factory=list)
    def record(self, event: str, **payload):
        self.trace.append({"ts": time.time(), "event": event, **payload})
    def store(self, key: str, value: Any): self.artifacts[key] = value
    def retrieve(self, key: str, default: Any = None): return self.artifacts.get(key, default)

class OrganLogger:
    def __init__(self, organ_name: str, level: str = "INFO"):
        self.organ = organ_name
        self._log = logging.getLogger(f"protogonos.organs.{organ_name}")
    def info(self, msg: str, **kw): self._log.info(msg, extra={"organ": self.organ, **kw})
    def warn(self, msg: str, **kw): self._log.warning(msg, extra={"organ": self.organ, **kw})
    def error(self, msg: str, **kw): self._log.error(msg, extra={"organ": self.organ, **kw})

class Tool:
    def __init__(self, name: str, description: str, func: Callable, schema: dict = None):
        self.name = name; self.description = description; self.func = func; self.schema = schema or {}
    async def execute(self, **kwargs):
        if asyncio.iscoroutinefunction(self.func): return await self.func(**kwargs)
        return self.func(**kwargs)
    def to_schema(self): return {"name": self.name, "description": self.description, "parameters": self.schema}

class LLMClient:
    def __init__(self, env: OrganEnv):
        self.model = env.llm_model; self.temperature = env.llm_temperature
        self.max_tokens = env.llm_max_tokens; self.endpoint = env.api_endpoint
        self.api_key = env.api_key; self.timeout = env.timeout_seconds
    async def generate(self, messages: list, *, tools: list = None,
                       temperature: float = None, max_tokens: int = None) -> dict:
        try:
            import httpx
            headers = {"Content-Type": "application/json"}
            if self.api_key: headers["Authorization"] = f"Bearer {self.api_key}"
            payload = {"model": self.model, "messages": messages,
                       "temperature": temperature or self.temperature,
                       "max_tokens": max_tokens or self.max_tokens}
            if tools: payload["tools"] = [{"type": "function", "function": t} for t in tools]
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.endpoint}/chat/completions",
                                        json=payload, headers=headers)
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            return {"id": f"resp-{uuid.uuid4().hex[:8]}", "model": self.model,
                    "choices": [{"index": 0, "message": {"role": "assistant",
                       "content": f"[LLM stub] {str(messages[-1])[:200]}"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}}

class BaseOrgan(ABC):
    name: str = "base"; description: str = "Base organ"
    def __init__(self, env: OrganEnv = None):
        self.env = env or OrganEnv()
        self.log = OrganLogger(self.name, self.env.log_level)
        self._llm: LLMClient = None
    def build(self): self._llm = LLMClient(self.env)
    async def start(self, ctx: OrganContext):
        ctx.state = OrganState.RUNNING; ctx.record("organ.start", organ=self.name)
    async def shutdown(self, ctx: OrganContext):
        ctx.state = OrganState.STOPPED; ctx.record("organ.stop", organ=self.name)
    @abstractmethod
    async def process(self, ctx: OrganContext) -> OrganContext: ...
    @property
    def llm(self) -> LLMClient:
        if self._llm is None: self.build()
        return self._llm
    @abstractmethod
    def tools(self) -> List[Tool]: ...
    @abstractmethod
    def system_prompt(self) -> str: ...
    def _build_messages(self, user_content: str, ctx: OrganContext):
        return [{"role": "system", "content": self.system_prompt()},
                {"role": "user", "content": user_content}]
    async def _llm_call(self, user_content: str, ctx: OrganContext, extra_tools: list = None) -> dict:
        tools = [t.to_schema() for t in (extra_tools or []) + self.tools()]
        messages = self._build_messages(user_content, ctx)
        t0 = time.monotonic()
        resp = await self.llm.generate(messages, tools=tools)
        ctx.record("llm.call", organ=self.name, elapsed=time.monotonic()-t0, tokens=resp.get("usage", {}))
        return resp
    async def _retry_llm(self, user_content: str, ctx: OrganContext, retries: int = None) -> dict:
        attempts = retries or self.env.max_retries
        for i in range(attempts):
            try: return await self._llm_call(user_content, ctx)
            except Exception as exc:
                self.log.warn(f"llm attempt {i+1}/{attempts} failed: {exc}")
                await asyncio.sleep(min(2 ** i, 10))
        raise RuntimeError(f"LLM call failed after {attempts} attempts")
