"""FastAPI application factory serving both REST API and offline-ready Browser Phone Simulator on port 3000."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import Settings, load_settings
from backend.security.rate_limit import CallRateLimiter
from backend.storage.session_store import SessionStore
from backend.storage.consent_store import ConsentStore
from backend.adapters.llm_adapter import LLMAdapter
from backend.adapters.speech_adapter import SpeechAdapterRegistry
from backend.adapters.telephony_adapter import TelephonyAdapter
from backend.engine.rule_loader import KnowledgeBase
from backend.engine.dialogue import DialogueOrchestrator
from backend.api.routes import build_router


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or load_settings()
    kb = KnowledgeBase(cfg.data_dir, stale_rule_days=cfg.stale_rule_days)
    sessions = SessionStore(ttl_minutes=cfg.session_ttl_minutes)
    consent_store = ConsentStore(cfg.db_path, retention_days=cfg.consent_retention_days)
    rate_limiter = CallRateLimiter(max_calls_per_day=cfg.max_calls_per_day)
    llm = LLMAdapter(api_key=cfg.anthropic_api_key)
    speech = SpeechAdapterRegistry(
        sarvam_key=cfg.sarvam_api_key, bhashini_key=cfg.bhashini_api_key
    )
    telephony = TelephonyAdapter(exotel_key=cfg.exotel_api_key)

    orchestrator = DialogueOrchestrator(
        settings=cfg,
        kb=kb,
        sessions=sessions,
        consent_store=consent_store,
        rate_limiter=rate_limiter,
        llm=llm,
        speech=speech,
        telephony=telephony,
    )

    app = FastAPI(
        title="Meri Yojana Saathi — Voice-First Welfare Navigator",
        version="1.0.0-prototype",
        description="Toll-free voice prototype helping rural Indians discover schemes, verify papers, apply, and recover from rejections.",
    )
    app.state.orchestrator = orchestrator
    app.state.settings = cfg

    @app.middleware("http")
    async def _no_cache_for_ui(request, call_next):
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(build_router(orchestrator, cfg))

    if cfg.frontend_dir.exists():
        app.mount("/static", StaticFiles(directory=str(cfg.frontend_dir)), name="static")

        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(str(cfg.frontend_dir / "index.html"))

    return app


app = create_app()
