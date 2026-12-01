import time
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Header, Query, Request, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entities import User, WorkspaceCredential
from app.schemas.query import QueryRequest, RoutingMode
from app.services.gateway.auth_service import get_optional_user
from app.services.gateway.workspace_auth import get_or_create_credential, rotate_credential
from app.api.v1.endpoints.query import submit_query

router = APIRouter()
admin_router = APIRouter()


class CredentialUpdateRequest(BaseModel):
    require_api_key: Optional[bool] = None
    allowed_origins: Optional[str] = None
    is_active: Optional[bool] = None


def _serialize_credential(cred: WorkspaceCredential) -> Dict[str, Any]:
    return {
        "tenant_id": cred.tenant_id,
        "api_key": cred.api_key,
        "widget_key": cred.widget_key,
        "allowed_origins": cred.allowed_origins or "",
        "require_api_key": bool(cred.require_api_key),
        "is_active": bool(cred.is_active),
        "rotated_at": cred.rotated_at,
    }


@admin_router.get("/connect/credentials/{tenant_id}", summary="Get or initialize workspace API & widget credentials")
def get_workspace_credentials(tenant_id: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    cred = get_or_create_credential(db, tenant_id)
    return _serialize_credential(cred)


@admin_router.put("/connect/credentials/{tenant_id}", summary="Update workspace API key enforcement & allowed domains")
def update_workspace_credentials(
    tenant_id: str,
    payload: CredentialUpdateRequest,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    cred = get_or_create_credential(db, tenant_id)
    if payload.require_api_key is not None:
        cred.require_api_key = payload.require_api_key
    if payload.allowed_origins is not None:
        cred.allowed_origins = payload.allowed_origins.strip()
    if payload.is_active is not None:
        cred.is_active = payload.is_active
    db.commit()
    db.refresh(cred)
    return _serialize_credential(cred)


@admin_router.post("/connect/credentials/{tenant_id}/rotate", summary="Rotate secret API key and/or public widget key")
def rotate_workspace_credentials(
    tenant_id: str,
    rotate_secret: bool = Query(True),
    rotate_widget: bool = Query(True),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    cred = rotate_credential(db, tenant_id, rotate_secret=rotate_secret, rotate_widget=rotate_widget)
    return _serialize_credential(cred)


class ChatMessage(BaseModel):
    role: str
    content: str


class OpenAIChatCompletionRequest(BaseModel):
    model: str = Field("auto", description="'auto' for adaptive routing or an explicit model ID")
    messages: List[ChatMessage] = Field(..., min_length=1)
    tenant_id: Optional[str] = Field(None, description="Tenant workspace ID (or pass X-Tenant-ID header)")
    user: Optional[str] = None
    bypass_cache: bool = False


@router.post(
    "/chat/completions",
    summary="OpenAI-compatible Chat Completions gateway routed through SafeCache X",
)
def openai_chat_completions(
    payload: OpenAIChatCompletionRequest,
    request: Request,
    x_tenant_id: Optional[str] = Header(None, alias="X-Tenant-ID"),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """Drop-in OpenAI chat/completions adapter delegating directly to the SafeCache X pipeline."""
    user_messages = [m.content.strip() for m in payload.messages if m.role == "user" and m.content.strip()]
    if not user_messages:
        raise HTTPException(status_code=400, detail="At least one non-empty user message is required.")

    effective_tenant = (
        (x_tenant_id or "").strip()
        or (payload.tenant_id or "").strip()
        or "default-tenant"
    )
    is_auto = payload.model.lower() in {"auto", "safecache-auto", "default", ""}

    query_req = QueryRequest(
        query=user_messages[-1],
        tenant_id=effective_tenant,
        user_id=payload.user,
        routing_mode=RoutingMode.AUTO if is_auto else RoutingMode.MANUAL,
        forced_model=None if is_auto else payload.model,
        bypass_cache=payload.bypass_cache,
    )

    result = submit_query(query_in=query_req, request=request, db=db, user=user)
    trace = result.trace

    return {
        "id": f"chatcmpl-{result.request_id}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": trace.selected_model or payload.model,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": result.answer,
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": trace.token_usage.get("input_tokens", 0),
            "completion_tokens": trace.token_usage.get("output_tokens", 0),
            "total_tokens": trace.token_usage.get("total_tokens", 0),
        },
        "safecache_trace": {
            "request_id": result.request_id,
            "tenant_id": effective_tenant,
            "cache_hit": trace.cache_hit,
            "tdo_decision": trace.tdo_decision.value if trace.tdo_decision else None,
            "grounding_verdict": trace.grounding_verdict,
            "grounding_score": trace.grounding_score,
            "latency_ms": trace.latency_ms,
            "estimated_saved_cost": trace.estimated_saved_cost,
        },
    }


@router.get("/widget.js", summary="Embeddable drop-in website chatbot widget script")
def get_chatbot_widget_script(
    tenant: Optional[str] = Query("default-tenant"),
    title: Optional[str] = Query("AI Assistant"),
):
    """Serves a zero-dependency floating chat widget script for any external web page."""
    js_template = r"""
(function () {
  if (window.__safecacheWidgetMounted) return;
  window.__safecacheWidgetMounted = true;

  var scriptEl = document.currentScript || (function () {
    var scripts = document.getElementsByTagName('script');
    return scripts[scripts.length - 1];
  })();

  var srcUrl = scriptEl && scriptEl.src ? scriptEl.src : '';
  var parsedOrigin = '';
  try {
    parsedOrigin = srcUrl ? new URL(srcUrl).origin : window.location.origin;
  } catch (e) {
    parsedOrigin = window.location.origin;
  }

  var apiBase = (scriptEl && scriptEl.getAttribute('data-api')) || parsedOrigin;
  var tenantId = (scriptEl && scriptEl.getAttribute('data-tenant')) || '__DEFAULT_TENANT__';
  var botTitle = (scriptEl && scriptEl.getAttribute('data-title')) || '__DEFAULT_TITLE__';
  var widgetKey = (scriptEl && scriptEl.getAttribute('data-key')) || '';

  var style = document.createElement('style');
  style.textContent =
    '#scx-launcher{position:fixed;bottom:24px;right:24px;z-index:99999;background:#0d9488;color:#fff;border:none;border-radius:9999px;padding:12px 18px;font-family:system-ui,-apple-system,sans-serif;font-size:13px;font-weight:600;cursor:pointer;box-shadow:0 10px 25px rgba(0,0,0,0.35);display:flex;align-items:center;gap:8px;}' +
    '#scx-launcher:hover{background:#14b8a6;}' +
    '#scx-box{position:fixed;bottom:82px;right:24px;width:360px;max-width:calc(100vw - 32px);height:480px;max-height:75vh;z-index:99999;background:#0f172a;color:#e2e8f0;border:1px solid #1e293b;border-radius:16px;box-shadow:0 20px 50px rgba(0,0,0,0.5);display:none;flex-direction:column;overflow:hidden;font-family:system-ui,-apple-system,sans-serif;}' +
    '#scx-hdr{background:#111827;padding:12px 16px;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;align-items:center;}' +
    '#scx-msgs{flex:1;padding:14px;overflow-y:auto;display:flex;flex-direction:column;gap:10px;font-size:13px;line-height:1.45;}' +
    '.scx-u{align-self:flex-end;background:#0d9488;color:#fff;padding:8px 12px;border-radius:12px 12px 2px 12px;max-width:85%;white-space:pre-line;word-break:break-word;}' +
    '.scx-b{align-self:flex-start;background:#1e293b;color:#f1f5f9;padding:10px 12px;border-radius:12px 12px 12px 2px;max-width:90%;white-space:pre-line;word-break:break-word;}' +
    '.scx-meta{margin-top:6px;font-size:10px;color:#5eead4;opacity:0.9;}' +
    '#scx-form{display:flex;gap:8px;padding:10px 12px;border-top:1px solid #1e293b;background:#111827;}' +
    '#scx-in{flex:1;background:#0f172a;color:#fff;border:1px solid #334155;border-radius:8px;padding:8px 10px;font-size:12px;outline:none;}' +
    '#scx-send{background:#0d9488;color:#fff;border:none;border-radius:8px;padding:8px 14px;font-size:12px;font-weight:600;cursor:pointer;}';
  document.head.appendChild(style);

  var btn = document.createElement('button');
  btn.id = 'scx-launcher';
  btn.type = 'button';
  btn.textContent = botTitle;

  var box = document.createElement('div');
  box.id = 'scx-box';
  box.innerHTML =
    '<div id="scx-hdr"><div><div style="font-weight:700;font-size:13px;color:#fff">' + botTitle + '</div><div style="font-size:10px;color:#94a3b8">Workspace: ' + tenantId + '</div></div><button id="scx-close" type="button" style="background:none;border:none;color:#94a3b8;font-size:18px;cursor:pointer;">&times;</button></div>' +
    '<div id="scx-msgs"><div class="scx-b">Hi! Ask a question related to <b>' + tenantId + '</b>.</div></div>' +
    '<form id="scx-form"><input id="scx-in" type="text" placeholder="Ask a question..." autocomplete="off" /><button id="scx-send" type="submit">Send</button></form>';

  document.body.appendChild(btn);
  document.body.appendChild(box);

  var msgs = box.querySelector('#scx-msgs');
  var form = box.querySelector('#scx-form');
  var input = box.querySelector('#scx-in');

  btn.onclick = function () {
    box.style.display = box.style.display === 'flex' ? 'none' : 'flex';
  };
  box.querySelector('#scx-close').onclick = function () {
    box.style.display = 'none';
  };

  function appendMsg(cls, text, metaText) {
    var wrap = document.createElement('div');
    wrap.className = cls;
    wrap.textContent = text;
    if (metaText) {
      var meta = document.createElement('div');
      meta.className = 'scx-meta';
      meta.textContent = metaText;
      wrap.appendChild(meta);
    }
    msgs.appendChild(wrap);
    msgs.scrollTop = msgs.scrollHeight;
  }

  form.onsubmit = function (e) {
    e.preventDefault();
    var q = (input.value || '').trim();
    if (!q) return;
    input.value = '';
    appendMsg('scx-u', q);

    var hdrs = { 'Content-Type': 'application/json' };
    if (widgetKey) hdrs['X-Widget-Key'] = widgetKey;

    fetch(apiBase.replace(/\/$/, '') + '/api/v1/query', {
      method: 'POST',
      headers: hdrs,
      body: JSON.stringify({ query: q, tenant_id: tenantId, routing_mode: 'auto' })
    })
      .then(function (r) {
        return r.json().then(function (d) { return { ok: r.ok, status: r.status, data: d }; });
      })
      .then(function (res) {
        var data = res.data || {};
        if (!res.ok) {
          appendMsg('scx-b', data.detail || ('Request rejected (' + res.status + '). Check API/Widget key or allowed domain.'));
          return;
        }
        var t = data.trace || {};
        var tag = t.cache_hit ? 'Cached Response' : (t.grounding_verdict || 'Verified');
        appendMsg('scx-b', data.answer || 'No response received.', tag + ' | ' + Math.round(t.latency_ms || 0) + ' ms');
      })
      .catch(function () {
        appendMsg('scx-b', 'Unable to reach SafeCache X endpoint. Check API URL and server status.');
      });
  };
})();
"""
    safe_tenant = "".join(c for c in (tenant or "default-tenant") if c.isalnum() or c in "-_.") or "default-tenant"
    safe_title = "".join(c for c in (title or "AI Assistant") if c.isalnum() or c in " -_.") or "AI Assistant"
    js_code = (
        js_template.replace("__DEFAULT_TENANT__", safe_tenant)
        .replace("__DEFAULT_TITLE__", safe_title)
        .strip()
    )
    return Response(content=js_code, media_type="application/javascript")
