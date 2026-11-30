"""Website-scoped capability registry and validated invocation adapter.

This deliberately contains no filesystem, process, desktop, payment, or account
authority. Browser-facing actions return dispatch intents; the browser remains
the execution authority for DOM and media operations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class WebsiteTool:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any], Any], dict[str, Any]]


def _page(args, session):
    return {"execution_status": "completed", "route": session.route, "demo_active": session.demo_active, "demo_screen": session.screen}


def _navigate(args, session):
    route = args.get("route")
    if not isinstance(route, str) or route not in session._website_routes:
        return {"execution_status": "failed", "error": "route_unavailable"}
    return {"execution_status": "accepted", "browser_dispatch": {"type": "navigate", "route": route}}


def _knowledge(args, session):
    query = str(args.get("query", "")).strip()
    if not query:
        return {"execution_status": "failed", "error": "query_required"}
    harness=getattr(session,'_harness',None)
    if harness is None: return {"execution_status":"failed","error":"knowledge_runtime_unavailable"}
    context,_,_,_=harness.relevant_context(session,query)
    return {"execution_status":"completed","query":query,"source":"AIMS/Crawl30/Crawl35","results":context[:8]}


def _browser_dispatch(kind):
    def handler(args, session):
        result = {"execution_status": "accepted", "browser_dispatch": {"type": kind, **args}}
        request_id = getattr(session, "_tool_request_id", None)
        if request_id:
            result["request_id"] = request_id
        return result
    return handler


def registry() -> dict[str, WebsiteTool]:
    text = {"type": "object", "additionalProperties": False}
    return {
        "website.current_page": WebsiteTool("website.current_page", "Read the visitor's current public page and demonstration state.", text, _page),
        "website.navigate": WebsiteTool("website.navigate", "Navigate to an approved public website route.", {"type":"object","properties":{"route":{"type":"string"}},"required":["route"],"additionalProperties":False}, _navigate),
        "website.retrieve_knowledge": WebsiteTool("website.retrieve_knowledge", "Retrieve relevant public website knowledge through AIMS and Crawl context.", {"type":"object","properties":{"query":{"type":"string","minLength":1}},"required":["query"],"additionalProperties":False}, _knowledge),
        "website.resolve_target": WebsiteTool("website.resolve_target", "Resolve a semantic pointer target in the live browser.", {"type":"object","properties":{"target_id":{"type":"string"}},"required":["target_id"],"additionalProperties":False}, _browser_dispatch("resolve_target")),
        "website.point": WebsiteTool("website.point", "Guide the ORB toward a resolved live target.", {"type":"object","properties":{"target_id":{"type":"string"}},"required":["target_id"],"additionalProperties":False}, _browser_dispatch("point")),
        "website.scroll": WebsiteTool("website.scroll", "Scroll a public page or resolved target into view.", {"type":"object","properties":{"target_id":{"type":"string"},"direction":{"type":"string","enum":["up","down"]}},"additionalProperties":False}, _browser_dispatch("scroll")),
        "website.demo": WebsiteTool("website.demo", "Control the public fictional product demonstration.", {"type":"object","properties":{"action":{"type":"string","enum":["start","resume","pause","exit"]},"screen":{"type":"string"}},"required":["action"],"additionalProperties":False}, _browser_dispatch("demo")),
        "website.media": WebsiteTool("website.media", "Control public video and media presentation.", {"type":"object","properties":{"action":{"type":"string","enum":["play","pause","seek"]},"seconds":{"type":"number"}},"required":["action"],"additionalProperties":False}, _browser_dispatch("media")),
        "website.speech": WebsiteTool("website.speech", "Control Pops listening or speaking state for the current visit.", {"type":"object","properties":{"action":{"type":"string","enum":["listen","stop_listening","stop_speaking"]}},"required":["action"],"additionalProperties":False}, _browser_dispatch("speech")),
        "listening.start": WebsiteTool("listening.start", "Start browser speech recognition after visitor consent.", text, _browser_dispatch("listening.start")),
        "listening.stop": WebsiteTool("listening.stop", "Stop active browser speech recognition.", text, _browser_dispatch("listening.stop")),
        "listening.resume": WebsiteTool("listening.resume", "Resume browser speech recognition after an interruption.", text, _browser_dispatch("listening.resume")),
        "listening.status": WebsiteTool("listening.status", "Read the current browser listening state.", text, _browser_dispatch("listening.status")),
        "website.session": WebsiteTool("website.session", "Read temporary visitor-session context without private customer data.", text, lambda args, session: {"execution_status":"completed","route":session.route,"demo_active":session.demo_active,"demo_screen":session.screen,"memory_items":session.memory.stats().get("count",0)}),
    }


def catalog() -> list[dict[str, Any]]:
    return [{"name": tool.name, "description": tool.description, "inputSchema": tool.input_schema} for tool in registry().values()]
