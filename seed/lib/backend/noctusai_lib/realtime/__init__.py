"""Provider-neutral realtime transport — the platform's first realtime
capability. See `KB § PATTERNS/common/realtime-sse-bus.md` for the why
(SSE over WS / Supabase Realtime here, the stream-vs-pub/sub reasoning,
the resume contract, the proxy-buffering trap).

Public surface:
- Bus: `RealtimeEvent`, `RealtimeBus` Protocol, `FakeRealtimeBus`,
  `RedisRealtimeBus`, `StreamRedis` Protocol, `get_realtime_bus` factory.
- Transport: `create_sse_router` (FastAPI router factory) +
  `sse_event_stream` (the framework-agnostic bus→SSE-frames core).

- Job progress: `JobProgress`, `publish_job_progress`, `create_job_progress_router`
  (per-job push; the browser half is `useJobProgress`).

Any live surface (WhatsApp/Instagram DM inbox, in-app chat, presence)
publishes onto an opaque `scope` string and mounts `create_sse_router`
with its own `scope_resolver` + `auth_dependency` — this module has no
knowledge of WhatsApp, connections, or auth.
"""

from noctusai_lib.realtime.bus import (
    DEFAULT_INBOX_TTL_SECONDS,
    FakeRealtimeBus,
    RealtimeBus,
    RealtimeEvent,
    RedisRealtimeBus,
    StreamRedis,
    get_realtime_bus,
    get_shared_realtime_bus,
    redact_values,
    reset_shared_realtime_buses,
)
from noctusai_lib.realtime.job_progress import (
    JOB_PROGRESS_EVENT,
    JobProgress,
    create_job_progress_router,
    job_progress_scope,
    job_progress_stream,
    publish_job_progress,
)
from noctusai_lib.realtime.sse import (
    AuthDependency,
    ScopeResolver,
    create_sse_router,
    sse_event,
    sse_event_stream,
)

__all__ = [
    "DEFAULT_INBOX_TTL_SECONDS",
    "JOB_PROGRESS_EVENT",
    "JobProgress",
    "create_job_progress_router",
    "job_progress_scope",
    "job_progress_stream",
    "publish_job_progress",
    "AuthDependency",
    "FakeRealtimeBus",
    "RealtimeBus",
    "RealtimeEvent",
    "RedisRealtimeBus",
    "ScopeResolver",
    "StreamRedis",
    "redact_values",
    "create_sse_router",
    "get_realtime_bus",
    "get_shared_realtime_bus",
    "reset_shared_realtime_buses",
    "sse_event",
    "sse_event_stream",
]
