"""FastAPI HTTP routes exposing the phone simulator, telemetry, and connector checks."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from backend.config import Settings
from backend.models import (
    ConnectorTestRequest,
    DTMFRequest,
    SessionActionRequest,
    StartCallRequest,
    TurnRequest,
)
from backend.engine.dialogue import DialogueOrchestrator, to_devanagari_tts


def build_router(orchestrator: DialogueOrchestrator, settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["Meri Yojana Saathi"])

    @router.get("/health")
    def health():
        return {
            "status": "ok",
            "service": "meri-yojana-saathi",
            "env": settings.app_env,
            "schemes_loaded": len(orchestrator.kb.schemes),
            "languages_loaded": list(orchestrator.kb.i18n.keys()),
            "integrations": settings.integrations_status,
        }

    @router.get("/schemes")
    def list_schemes():
        return {
            "count": len(orchestrator.kb.schemes),
            "schemes": [
                {
                    "id": s["id"],
                    "name_en": s["name_en"],
                    "name_hi": s["name_hi"],
                    "level": s["level"],
                    "source_url": s["source_url"],
                    "last_verified": str(s["last_verified"]),
                }
                for s in orchestrator.kb.schemes
            ],
        }

    @router.post("/call/start")
    def start_call(req: StartCallRequest):
        session, error = orchestrator.start_call(
            phone_number=req.phone_number,
            call_type=req.call_type,
            language_hint=req.language_hint,
            simulate_outage=req.simulate_outage,
        )
        if error or session is None:
            raise HTTPException(status_code=429, detail=error or "Rate limit exceeded")
        return {
            "session": session.model_dump(),
            "tts_text": to_devanagari_tts(session.last_bot_reply, session.language),
            "rate_limit": {
                "used": orchestrator.rate_limiter.get_usage(session.phone_hash),
                "max": settings.max_calls_per_day,
            },
        }

    @router.post("/call/turn")
    def send_turn(req: TurnRequest):
        try:
            session = orchestrator.handle_turn(
                session_id=req.session_id,
                raw_text=req.text,
                confidence=req.confidence,
                simulate_outage=req.simulate_outage,
            )
            return {
                "session": session.model_dump(),
                "tts_text": to_devanagari_tts(session.last_bot_reply, session.language),
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/call/dtmf")
    def send_dtmf(req: DTMFRequest):
        try:
            session = orchestrator.handle_dtmf(req.session_id, req.digit)
            return {
                "session": session.model_dump(),
                "tts_text": to_devanagari_tts(session.last_bot_reply, session.language),
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/call/drop")
    def drop_call(req: SessionActionRequest):
        try:
            session = orchestrator.drop_call(req.session_id)
            return {"session": session.model_dump()}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/call/resume")
    def resume_call(req: StartCallRequest):
        try:
            session, resumed = orchestrator.resume_dropped_call(req.phone_number)
        except PermissionError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        return {
            "resumed_from_consent_store": resumed,
            "session": session.model_dump(),
            "tts_text": to_devanagari_tts(session.last_bot_reply, session.language),
        }

    @router.post("/call/delete-data")
    def delete_data(req: SessionActionRequest):
        try:
            result = orchestrator.delete_data(req.session_id)
            session = result["session"]
            return {
                "deleted_db_records": result["deleted_db_records"],
                "session": session.model_dump(),
                "tts_text": to_devanagari_tts(session.last_bot_reply, session.language),
            }
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/connectors/test")
    def test_connector(req: ConnectorTestRequest):
        if req.connector == "claude_llm":
            r = orchestrator.llm.test_connection(req.sample_text)
            return {"connector": req.connector, "ok": r.ok, "mode": r.mode, "message": r.message}
        if req.connector in {"sarvam_speech", "bhashini_speech"}:
            r = orchestrator.speech.test_provider(req.connector)
            return {"connector": req.connector, "ok": r.ok, "mode": r.mode, "message": r.message}
        if req.connector == "exotel_telephony":
            r = orchestrator.telephony.test_connection()
            return {"connector": req.connector, **r}
        raise HTTPException(status_code=400, detail=f"Unknown connector: {req.connector}")

    return router
