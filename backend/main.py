from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_local_env() -> None:
  for env_path in (REPO_ROOT / ".env", REPO_ROOT / ".env.local"):
    if not env_path.exists():
      continue

    for raw_line in env_path.read_text(
      encoding="utf-8",
      errors="ignore",
    ).splitlines():
      line = raw_line.strip()

      if not line or line.startswith("#") or "=" not in line:
        continue

      key, value = line.split("=", 1)
      key = key.strip()
      value = value.strip().strip('"').strip("'")

      if key:
        os.environ[key] = value


_load_local_env()

POINTER_ESCALATION_ROOT = REPO_ROOT / "orb_pointer_human_escalate"
TTS_CACHE_DIR = Path(os.getenv("ORB_TTS_CACHE_DIR", str(REPO_ROOT / "data" / "tts_cache")))
TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
ORB_WEAVER_CONTEXT_PATH = Path(os.getenv(
  "ORB_WEAVER_CONTEXT_PATH",
  str(REPO_ROOT / "data" / "orb-weaver" / "pops.spruked.com" / "website_orb_context" / "latest_context.json"),
))

app = FastAPI(title="Pops Website ORB API")

_tts_locks: dict[str, asyncio.Lock] = {}


def _wsl_windows_host_gateway() -> str:
  try:
    for line in Path("/etc/resolv.conf").read_text(encoding="utf-8").splitlines():
      parts = line.split()
      if len(parts) >= 2 and parts[0] == "nameserver":
        return parts[1]
  except OSError:
    pass
  return "127.0.0.1"


def _local_llm_url() -> str:
  configured = os.getenv("LOCAL_LLM_URL", "").strip()
  return configured or f"http://{_wsl_windows_host_gateway()}:40343/v1"
_mcp_tool_name_pattern = re.compile(r'"name"\s*:\s*"([^"]+)"')


class WebsiteTextRequest(BaseModel):
  transcript: str
  synthesize_tts: bool = True


class TTSRequest(BaseModel):
  text: str
  provider: str | None = None


class CheckoutItem(BaseModel):
  id: str
  quantity: int = 1


class SquareCheckoutRequest(BaseModel):
  items: list[CheckoutItem]
  name: str = ""
  email: str = ""
  note: str = ""


class SquarePaymentRequest(SquareCheckoutRequest):
  source_id: str
  verification_token: str = ""


PRODUCT_CATALOG: dict[str, dict[str, Any]] = {
  "guardian-intro": {
    "name": "Guardian Access",
    "price_cents": 9900,
  },
  "sponsor": {
    "name": "Sponsor a Father",
    "price_cents": 2500,
  },
  "membership": {
    "name": "POPS Membership",
    "price_cents": 1299,
  },
}


def _fallback_pulse() -> dict[str, Any]:
  return {
    "cognitive_mode": "READY",
    "glow_intensity": 0.72,
  }


def _orb_cognitive_pulse(transcript: str) -> dict[str, Any]:
  del transcript
  return _fallback_pulse()


def _memory_context(_transcript: str) -> str | None:
  context = _load_orb_weaver_context()
  if not context:
    return None

  crawl = context.get("pointer_plot_map", {})
  diagnostics = crawl.get("diagnostics", {}) if isinstance(crawl, dict) else {}
  crawl_id = crawl.get("source_crawl_job_id", "latest") if isinstance(crawl, dict) else "latest"
  return (
    f"Orb Weaver crawl {crawl_id} context loaded with "
    f"{diagnostics.get('unique_verified_guidance_targets', 0)} guidance-eligible targets; "
    f"{diagnostics.get('unresolved_guidance_targets', 0)} targets still require verification; "
    f"{diagnostics.get('route_locator_conflict_count', 0)} route/locator conflicts. "
    "Use only explicit verified website targets for live pointing."
  )


@lru_cache(maxsize=1)
def _load_orb_weaver_context() -> dict[str, Any] | None:
  if not ORB_WEAVER_CONTEXT_PATH.exists():
    return None
  try:
    payload = json.loads(ORB_WEAVER_CONTEXT_PATH.read_text(encoding="utf-8"))
  except (OSError, ValueError) as exc:
    print(f"Orb Weaver context unavailable: {exc}")
    return None
  return payload if isinstance(payload, dict) else None


def _desktop_mcp_root() -> Path:
  configured_root = Path(os.getenv("ORB_DESKTOP_MCP_ROOT", "/mnt/r/mcp_server"))
  if configured_root.exists():
    return configured_root

  legacy_typo_root = Path("/mnt/r/mpc_server")
  canonical_root = Path("/mnt/r/mcp_server")
  if configured_root == legacy_typo_root and canonical_root.exists():
    return canonical_root

  return configured_root


def _desktop_mcp_server_path() -> Path:
  return _desktop_mcp_root() / "orb_mcp_server.py"


def _read_desktop_mcp_tool_names(server_path: Path) -> list[str]:
  if not server_path.exists():
    return []
  try:
    source = server_path.read_text(encoding="utf-8", errors="ignore")
  except OSError:
    return []
  names = []
  seen = set()
  for name in _mcp_tool_name_pattern.findall(source):
    if name.startswith("orb_") and name not in seen:
      seen.add(name)
      names.append(name)
  return names


def _square_api_base() -> str:
  environment = os.getenv(
    "SQUARE_ENVIRONMENT",
    "production",
  ).strip().lower()

  if environment == "sandbox":
    return "https://connect.squareupsandbox.com"

  return "https://connect.squareup.com"


def _square_environment() -> str:
  environment = os.getenv(
    "SQUARE_ENVIRONMENT",
    "production",
  ).strip().lower()

  return "sandbox" if environment == "sandbox" else "production"


def _square_credentials() -> dict[str, str]:
  return {
    "access_token": os.getenv("SQUARE_ACCESS_TOKEN", "").strip(),
    "application_id": os.getenv("SQUARE_APPLICATION_ID", "").strip(),
    "location_id": os.getenv("SQUARE_LOCATION_ID", "").strip(),
    "version": os.getenv("SQUARE_VERSION", "2026-07-15").strip(),
  }


def _square_headers(credentials: dict[str, str]) -> dict[str, str]:
  return {
    "Authorization": f"Bearer {credentials['access_token']}",
    "Square-Version": credentials["version"],
    "Content-Type": "application/json",
  }


def _paypal_environment() -> str:
  environment = os.getenv(
    "PAYPAL_ENVIRONMENT",
    "sandbox",
  ).strip().lower()

  return "production" if environment in {"production", "live"} else "sandbox"


def _paypal_api_base() -> str:
  if _paypal_environment() == "production":
    return "https://api-m.paypal.com"

  return "https://api-m.sandbox.paypal.com"


def _paypal_credentials() -> dict[str, str]:
  environment = _paypal_environment()

  if environment == "production":
    client_id = (
      os.getenv("PAYPAL_LIVE_CLIENT_ID", "")
      or os.getenv("PAYPAL_CLIENT_ID", "")
      or os.getenv("PAYPAL_API_CLIENT_ID", "")
    )
    client_secret = (
      os.getenv("PAYPAL_LIVE_CLIENT_SECRET", "")
      or os.getenv("PAYPAL_CLIENT_SECRET", "")
      or os.getenv("PAYPAL_API_SECRET", "")
      or os.getenv("PAYPAL_SECRET", "")
    )
  else:
    client_id = (
      os.getenv("PAYPAL_SANDBOX_CLIENT_ID", "")
      or os.getenv("PAYPAL_CLIENT_ID", "")
      or os.getenv("PAYPAL_API_CLIENT_ID", "")
    )
    client_secret = (
      os.getenv("PAYPAL_SANDBOX_CLIENT_SECRET", "")
      or os.getenv("PAYPAL_CLIENT_SECRET", "")
      or os.getenv("PAYPAL_API_SECRET", "")
      or os.getenv("PAYPAL_SECRET", "")
    )

  return {
    "client_id": client_id.strip(),
    "client_secret": client_secret.strip(),
  }


def _validated_square_line_items(
  items: list[CheckoutItem],
) -> list[dict[str, Any]]:
  line_items: list[dict[str, Any]] = []

  for item in items:
    product = PRODUCT_CATALOG.get(item.id)

    if not product:
      continue

    quantity = max(1, min(int(item.quantity), 99))

    line_items.append({
      "name": product["name"],
      "quantity": str(quantity),
      "base_price_money": {
        "amount": product["price_cents"],
        "currency": "USD",
      },
    })

  if not line_items:
    raise HTTPException(
      status_code=400,
      detail="No valid checkout items were provided.",
    )

  return line_items


async def _transcribe_with_faster_whisper(audio_bytes: bytes, filename: str, content_type: str = "audio/webm") -> str:
  if not audio_bytes:
    raise HTTPException(status_code=400, detail="No audio was received.")

  stt_provider = os.getenv("ORBOT_STT_PROVIDER", "voicestudio").strip().lower()
  if stt_provider == "voicestudio":
    base_url = os.getenv("ORBOT_VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")
    stt_url = f"{base_url}/v1/audio/transcriptions"
    files = {"file": (filename or "website-orb.webm", audio_bytes, content_type)}
    data = {
      "model": os.getenv("ORBOT_VOICESTUDIO_STT_MODEL", "Systran/faster-whisper-large-v3"),
      "response_format": "json",
    }
  else:
    stt_url = os.getenv("FASTER_WHISPER_STT_URL", "").strip()
    files = {"file": (filename or "website-orb.webm", audio_bytes, content_type)}
    data = None
    if not stt_url:
      raise HTTPException(status_code=503, detail="Voice Studio speech recognition is not configured.")
  last_error: Exception | None = None
  for attempt in range(2):
    try:
      async with httpx.AsyncClient(timeout=45) as client:
        vs_key = os.getenv("ORBOT_VOICESTUDIO_API_KEY", "").strip()
        response = await client.post(stt_url, files=files, data=data, headers={"Authorization": f"Bearer {vs_key}"} if vs_key else None)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
          raise ValueError("STT returned an invalid response.")
      break
    except Exception as exc:
      last_error = exc
      if attempt == 0:
        await asyncio.sleep(0.35)
  else:
    raise HTTPException(status_code=502, detail=f"STT failed: {last_error}") from last_error

    if not product:
      continue

    catalog_items.append({
      "id": item.id,
      "name": product["name"],
      "quantity": max(1, min(int(item.quantity), 99)),
      "price_cents": int(product["price_cents"]),
    })

def _local_fallback_answer(transcript: str) -> str:
  compact = " ".join(transcript.split())
  if not compact:
    return "I did not catch enough to answer yet."

  context = _load_orb_weaver_context() or {}
  page_knowledge = context.get("page_knowledge", [])
  if isinstance(page_knowledge, list):
    terms = [term for term in re.findall(r"[a-z0-9-]+", compact.lower()) if len(term) > 3]
    best_page: dict[str, Any] | None = None
    best_score = 0
    for page in page_knowledge:
      if not isinstance(page, dict):
        continue
      route = str(page.get("route") or "/").lower()
      title = str(page.get("title") or "").lower()
      haystack = " ".join(
        str(page.get(key, ""))
        for key in ("route", "title", "summary", "content_excerpt")
      ).lower()
      if not terms:
        continue
      score = sum(term in haystack for term in terms)
      score += sum(10 for term in terms if term in route or term in title)
      if score > best_score:
        best_score = score
        best_page = page

    if best_page is not None and best_score >= min(2, len(terms)):
      title = str(best_page.get("title") or "This POPS page")
      route = str(best_page.get("route") or "/")
      summary = " ".join(str(best_page.get("content_excerpt") or best_page.get("summary") or "").split())
      if summary:
        return f"{title} is at {route}. {summary[:240]}"

  return "I heard you. I can help with POPS records, evidence organization, and court-safe wording."


async def _llm_orb_spoken_output(transcript: str, pulse: dict[str, Any]) -> tuple[str, str]:
  intelligence_provider = os.getenv("ORBOT_INTELLIGENCE_PROVIDER", "nvidia").strip().lower()
  if intelligence_provider == "nvidia":
    api_key = os.getenv("NVIDIA_API_KEY", "").strip()
    if not api_key:
      return "Pops intelligence is not configured yet.", "nvidia-unconfigured"
    llm_url = os.getenv("ORBOT_NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1").rstrip("/") + "/chat/completions"
    model = os.getenv("ORBOT_NVIDIA_MODEL", "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning").strip()
  else:
    llm_url = _local_llm_url()
    model = os.getenv("LOCAL_LLM_MODEL", "").strip()
  timeout = float(os.getenv("LOCAL_LLM_TIMEOUT_SECONDS", "90"))
  if not llm_url:
    return "The POPS language model is unavailable right now.", "llm-error"

  memory_context = _memory_context(transcript) or "No Orb Weaver crawl context is available."
  prompt = (
    "You are Pops, the POPS website ORB. Answer in one short spoken sentence. "
    "No markdown, no private internals, and do not invent facts. "
    f"Cognitive mode: {pulse.get('cognitive_mode', 'READY')}. "
    f"Website context: {memory_context} "
    f"User said: {transcript}"
  )

  try:
    async with httpx.AsyncClient(timeout=timeout) as client:
      normalized_llm_url = llm_url.rstrip("/")
      if intelligence_provider == "nvidia":
        completions_url = normalized_llm_url
      elif normalized_llm_url.endswith("/v1"):
        completions_url = f"{normalized_llm_url}/chat/completions"
      elif normalized_llm_url.endswith("/v1/chat/completions"):
        completions_url = normalized_llm_url
      else:
        completions_url = None

      if completions_url:
        response = await client.post(
          completions_url,
          json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": float(os.getenv("LOCAL_LLM_TEMPERATURE", "0.35")),
            "max_tokens": int(os.getenv("ORBOT_NVIDIA_MAX_TOKENS" if intelligence_provider == "nvidia" else "LOCAL_LLM_NUM_PREDICT", "1024" if intelligence_provider == "nvidia" else "32")),
            **({"response_format": {"type": "json_object"}} if intelligence_provider == "nvidia" else {}),
          },
          headers={"Authorization": f"Bearer {os.getenv('NVIDIA_API_KEY')}"} if intelligence_provider == "nvidia" else None,
        )
      else:
        response = await client.post(
          llm_url,
          json={
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
              "num_ctx": int(os.getenv("LOCAL_LLM_NUM_CTX", "512")),
              "num_predict": int(os.getenv("LOCAL_LLM_NUM_PREDICT", "32")),
              "temperature": float(os.getenv("LOCAL_LLM_TEMPERATURE", "0.35")),
            },
          },
        )
      response.raise_for_status()
      payload = response.json()
  except Exception as exc:
    print(f"Pops LLM fallback: {exc}")
    return "The POPS language model is unavailable right now.", "llm-error"

  text = ""
  if isinstance(payload.get("choices"), list) and payload["choices"]:
    text = payload["choices"][0].get("message", {}).get("content", "")
  if not text:
    text = payload.get("response", "") or payload.get("text", "")

  text = " ".join(str(text).strip().split())
  if not text:
    return "The POPS language model did not return a final answer.", "llm-error"
  return text[:360], "nvidia-nemotron" if intelligence_provider == "nvidia" else "local-llm"


def _tts_digest(text: str, provider: str, voice: str, model: str) -> str:
  key = json.dumps({"text": text, "provider": provider, "voice": voice, "model": model}, sort_keys=True)
  return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


async def _write_tts_response(response: httpx.Response, target: Path) -> None:
  content_type = response.headers.get("content-type", "")
  if "application/json" in content_type:
    payload = response.json()
    if payload.get("audio_base64"):
      target.write_bytes(base64.b64decode(payload["audio_base64"]))
      return
    if payload.get("audio"):
      target.write_bytes(base64.b64decode(payload["audio"]))
      return
    audio_url = payload.get("audio_url") or payload.get("url")
    if audio_url:
      async with httpx.AsyncClient(timeout=45) as client:
        audio_response = await client.get(str(audio_url))
        audio_response.raise_for_status()
        target.write_bytes(audio_response.content)
      return
    raise ValueError("TTS JSON did not include audio bytes or URL.")

  target.write_bytes(response.content)


async def _synthesize_orb_tts(text: str, provider: str | None = None) -> tuple[str | None, str | None, str | None]:
  cleaned = " ".join(text.split()).strip()
  if not cleaned:
    return None, None, "No TTS text was provided."

  TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
  active_provider = (provider or os.getenv("ORB_TTS_PROVIDER", "voicestudio")).lower()
  if active_provider == "voicestudio":
    url = os.getenv("ORBOT_VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/") + "/v1/audio/speech"
    model = os.getenv("ORBOT_VOICESTUDIO_MODEL", "omnivoice")
    voice = os.getenv("ORBOT_VOICESTUDIO_VOICE", "40d388b3")
    payload_mode = "voicestudio"
  elif active_provider == "qwen":
    url = os.getenv("ORB_TTS_QWEN_URL", "").strip()
    model = os.getenv("ORB_TTS_QWEN_MODEL", "qwen-tts")
    voice = os.getenv("ORB_TTS_QWEN_VOICE", "OrbWeaver")
    payload_mode = os.getenv("ORB_TTS_QWEN_PAYLOAD_MODE", "qwen-custom")
  else:
    active_provider = "kokoro"
    url = os.getenv("ORB_TTS_KOKORO_URL", "http://127.0.0.1:8880/speak").strip()
    model = os.getenv("ORB_TTS_KOKORO_MODEL", "kokoro")
    voice = os.getenv("ORB_TTS_KOKORO_VOICE", "am_echo")
    payload_mode = os.getenv("ORB_TTS_KOKORO_PAYLOAD_MODE", "kokoro-direct")

  if not url:
    return None, active_provider, "TTS provider URL is not configured."

  audio_id = _tts_digest(cleaned, active_provider, voice, model)
  target = TTS_CACHE_DIR / f"{audio_id}.wav"
  if target.exists() and target.stat().st_size > 44:
    return f"/api/orb/tts/{target.name}", active_provider, None

  lock = _tts_locks.setdefault(audio_id, asyncio.Lock())
  async with lock:
    if target.exists() and target.stat().st_size > 44:
      return f"/api/orb/tts/{target.name}", active_provider, None

    if payload_mode == "voicestudio":
      payload = {"model": model, "voice": voice, "input": cleaned, "response_format": "wav"}
    elif payload_mode == "kokoro-direct":
      payload = {"text": cleaned, "voice": voice, "model": model, "format": os.getenv("ORB_TTS_KOKORO_FORMAT", "wav")}
    elif payload_mode == "qwen-custom":
      payload = {
        "text": cleaned,
        "model": model,
        "voice": voice,
        "language": os.getenv("ORB_TTS_QWEN_LANGUAGE", "English"),
        "instruct": os.getenv("ORB_TTS_QWEN_INSTRUCT", "A warm, confident adult male assistant voice."),
        "format": os.getenv("ORB_TTS_QWEN_FORMAT", "wav"),
      }
    else:
      payload = {"text": cleaned, "voice": voice, "model": model}

    fd, tmp_name = tempfile.mkstemp(suffix=".wav", dir=TTS_CACHE_DIR)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
      async with httpx.AsyncClient(timeout=float(os.getenv("ORB_TTS_TIMEOUT_SECONDS", "45"))) as client:
        vs_key = os.getenv("ORBOT_VOICESTUDIO_API_KEY", "").strip()
        response = await client.post(url, json=payload, headers={"Authorization": f"Bearer {vs_key}"} if vs_key else None)
        response.raise_for_status()
        await _write_tts_response(response, tmp)
      if tmp.stat().st_size <= 44:
        raise ValueError("TTS returned an empty audio file.")
      tmp.replace(target)
      return f"/api/orb/tts/{target.name}", active_provider, None
    except Exception as exc:
      tmp.unlink(missing_ok=True)
      return None, active_provider, str(exc)


async def _build_orb_response(transcript: str, synthesize_tts: bool = True) -> dict[str, Any]:
  cleaned = " ".join(transcript.split()).strip()
  if not cleaned:
    raise HTTPException(status_code=422, detail="Transcript is empty.")

  pulse = _orb_cognitive_pulse(cleaned)
  spoken_output, llm_source = await _llm_orb_spoken_output(cleaned, pulse)
  audio_url = None
  provider = None
  tts_error = None
  if synthesize_tts:
    audio_url, provider, tts_error = await _synthesize_orb_tts(spoken_output)

  return {
    "transcript": cleaned,
    "spoken_output": spoken_output,
    "cognitive_pulse": pulse,
    "llm_source": llm_source,
    "memory_context": _memory_context(cleaned),
    "tts_audio_url": audio_url,
    "tts_provider": provider,
    "tts_error": tts_error,
  }


@app.post("/api/orb/website-voice")
async def website_voice(audio: UploadFile = File(...)) -> dict[str, Any]:
  audio_bytes = await audio.read()
  transcript = await _transcribe_with_faster_whisper(
    audio_bytes, audio.filename or "website-orb.webm", audio.content_type or "audio/webm"
  )
  return await _build_orb_response(transcript)


@app.post("/api/orb/website-text")
async def website_text(request: WebsiteTextRequest) -> dict[str, Any]:
  return await _build_orb_response(request.transcript, synthesize_tts=request.synthesize_tts)


@app.post("/api/orb/tts")
async def synthesize_tts(request: TTSRequest) -> dict[str, Any]:
  audio_url, provider, tts_error = await _synthesize_orb_tts(request.text, request.provider)
  return {
    "transcript": request.text,
    "spoken_output": request.text,
    "cognitive_pulse": _fallback_pulse(),
    "llm_source": "tts-only",
    "memory_context": None,
    "tts_audio_url": audio_url,
    "tts_provider": provider,
    "tts_error": tts_error,
  }


@app.post("/api/checkout/square")
async def create_square_checkout(request: SquareCheckoutRequest) -> dict[str, Any]:
  # Retire the unauthenticated, caller-priced legacy route. Authenticated, durable
  # Guardian sandbox checkout lives behind the customer session boundary.
  del request
  raise HTTPException(status_code=503, detail="Checkout is disabled on this development API.")


@app.post("/api/checkout/paypal/orders/{order_id}/capture")
async def capture_paypal_order(order_id: str) -> dict[str, Any]:
  if not order_id.strip():
    raise HTTPException(
      status_code=400,
      detail="PayPal order ID is required.",
    )

  access_token = await _paypal_access_token()

@app.get("/api/orb/capabilities")
async def capabilities() -> dict[str, Any]:
  configured_tesseract = os.getenv("TESSERACT_CMD")
  tesseract_path = shutil.which("tesseract")
  configured_mcp_root = os.getenv("ORB_DESKTOP_MCP_ROOT", "/mnt/r/mcp_server")
  resolved_mcp_root = _desktop_mcp_root()
  mcp_server = _desktop_mcp_server_path()
  stt_url = os.getenv("FASTER_WHISPER_STT_URL", "http://127.0.0.1:13000/stt")
  tts_provider = os.getenv("ORB_TTS_PROVIDER", "kokoro").lower()
  tts_url = os.getenv("ORB_TTS_QWEN_URL" if tts_provider == "qwen" else "ORB_TTS_KOKORO_URL", "http://127.0.0.1:8880/speak")
  local_llm_url = _local_llm_url()

  return {
    "status": "ok",
    "tesseract": {
      "available": bool(tesseract_path or (configured_tesseract and Path(configured_tesseract).exists())),
      "path": tesseract_path,
      "configured_path": configured_tesseract,
    },
    "stt": {
      "configured": bool(stt_url),
      "url": stt_url,
    },
    "tts": {
      "provider": tts_provider,
      "configured": bool(tts_url),
      "cache_dir": str(TTS_CACHE_DIR),
    },
    "local_llm": {
      "configured": bool(local_llm_url),
      "url": local_llm_url,
      "model": os.getenv("LOCAL_LLM_MODEL") or None,
    },
    "desktop_mcp": {
      "enabled": os.getenv("ORB_DESKTOP_MCP_ENABLED", "true").lower() == "true",
      "root": str(resolved_mcp_root),
      "configured_root": configured_mcp_root,
      "server_path": str(mcp_server),
      "server_exists": mcp_server.exists(),
      "relay_url": os.getenv("ORB_DESKTOP_MCP_URL") or None,
    },
    "pointer_human_escalation": {
      "root": str(POINTER_ESCALATION_ROOT),
      "available": POINTER_ESCALATION_ROOT.exists(),
      "runtime_exists": (POINTER_ESCALATION_ROOT / "pointerRuntime.ts").exists(),
      "escalation_exists": (POINTER_ESCALATION_ROOT / "orbEscalation.ts").exists(),
      "python_schema_exists": (POINTER_ESCALATION_ROOT / "pointer_plot_schema.py").exists(),
      "integration_status": "available_in_repo_not_runtime_wired",
    },
    "dock_adapter": {
      "websocket_url": "ws://localhost:8000/ws/orb_assistant",
    },
  }


@app.post("/api/checkout/square/payment")
async def create_square_payment(
  request: SquarePaymentRequest,
) -> dict[str, Any]:
  credentials = _square_credentials()

  if not credentials["access_token"] or not credentials["location_id"]:
    raise HTTPException(
      status_code=503,
      detail=(
        "Square checkout is not configured. "
        "Set SQUARE_ACCESS_TOKEN and SQUARE_LOCATION_ID."
      ),
    )

  source_id = request.source_id.strip()

  if not source_id:
    raise HTTPException(
      status_code=400,
      detail="Square did not return a payment token.",
    )

  line_items = _validated_square_line_items(request.items)
  amount_cents = _square_order_total_cents(line_items)
  note = _payment_note(request)

  try:
    async with httpx.AsyncClient(timeout=30) as client:
      order_response = await client.post(
        f"{_square_api_base()}/v2/orders",
        headers=_square_headers(credentials),
        json={
          "idempotency_key": str(uuid.uuid4()),
          "order": {
            "location_id": credentials["location_id"],
            "source": {
              "name": "POPS Website",
            },
            "line_items": line_items,
          },
        },
      )

      if order_response.status_code >= 400:
        raise _square_http_exception(order_response, "Square order creation failed.")

      order_payload = order_response.json()
      order_id = (order_payload.get("order") or {}).get("id")

      if not order_id:
        raise HTTPException(
          status_code=502,
          detail="Square did not return an order ID.",
        )

      payment_payload: dict[str, Any] = {
        "idempotency_key": str(uuid.uuid4()),
        "source_id": source_id,
        "location_id": credentials["location_id"],
        "order_id": order_id,
        "amount_money": {
          "amount": amount_cents,
          "currency": "USD",
        },
        "autocomplete": True,
        "note": note,
      }

      if request.email.strip():
        payment_payload["buyer_email_address"] = request.email.strip()

      if request.verification_token.strip():
        payment_payload["verification_token"] = request.verification_token.strip()

      payment_response = await client.post(
        f"{_square_api_base()}/v2/payments",
        headers=_square_headers(credentials),
        json=payment_payload,
      )
  except HTTPException:
    raise
  except Exception as exc:
    raise HTTPException(
      status_code=502,
      detail=f"Square payment request failed: {exc}",
    ) from exc

  if payment_response.status_code >= 400:
    raise _square_http_exception(payment_response, "Square payment failed.")

  square_payload = payment_response.json()
  payment = square_payload.get("payment") or {}

  return {
    "payment_id": payment.get("id"),
    "order_id": payment.get("order_id"),
    "status": payment.get("status"),
    "receipt_url": payment.get("receipt_url"),
  }


def _square_http_exception(
  response: httpx.Response,
  fallback_detail: str,
) -> HTTPException:
  detail = fallback_detail

  try:
    square_payload = response.json()

    if square_payload.get("errors"):
      first_error = square_payload["errors"][0]
      detail = (
        first_error.get("detail")
        or first_error.get("code")
        or detail
      )
  except ValueError:
    detail = response.text or detail

  return HTTPException(
    status_code=response.status_code,
    detail=detail,
  )


def _paypal_http_exception(
  response: httpx.Response,
  fallback_detail: str,
) -> HTTPException:
  detail = fallback_detail

  try:
    paypal_payload = response.json()
    details = paypal_payload.get("details")

    if isinstance(details, list) and details:
      detail = details[0].get("description") or details[0].get("issue") or detail
    else:
      detail = paypal_payload.get("message") or paypal_payload.get("name") or detail
  except ValueError:
    detail = response.text or detail

  return HTTPException(
    status_code=response.status_code,
    detail=detail,
  )
