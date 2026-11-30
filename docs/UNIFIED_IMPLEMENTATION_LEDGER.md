# Unified Intelligent Presence — Completion Ledger

| Requirement | Status | Evidence / limitation |
|---|---|---|
| Authoritative `main` repository | Complete | `main` is the only local and remote branch. |
| Nemotron intelligence | Operational | `backend/orb_harness.py` uses the configured NVIDIA endpoint/model. |
| Canonical POPS inculcation | Operational | `inculcation/POPS_Inculcation.md`; included as first system context on each inference. |
| Epistemic governance invariant | Preserved, integration pending | Behavioral initiative may remain flexible, but TPC, Correspondence Engine, and Doctrine v1 may not be disabled, bypassed, or substituted. See `docs/ARCHITECTURAL_INVARIANTS.md`; their runtime interfaces are not connected in this website checkout. |
| Crawl 30 environmental knowledge | Operational | Existing validated loader and AIMS retrieval remain active. |
| Crawl 35 environmental knowledge | Operational | Export and supplement artifacts preserved; semantic context is retrieved by route/query. |
| AIMS public memory | Operational | `AIMSMemorySystem`, matrix `pops_public_website`, existing `.local/orb/public-memory`. |
| Visitor short-term memory | Operational / volatile | `ShortTermMemory` is isolated per visitor; no durable private transcript storage. |
| Session restart recovery | Partial | Client retries a 401 and establishes a new volatile session; old in-memory turns cannot survive process loss. Active visits have no inactivity expiry, and lifecycle state is tracked per visitor. |
| Intelligent lifecycle / reassessment | Operational server loop | Tool-result continuations increment bounded lifecycle state, trigger a real reassessment response after 12 chained actions, and expose engagement state through `/api/orb/engagement`. |
| Voice Studio shared service | Operational | Shared endpoint and credential; Pops profile is Phil (`0c3188b8`). |
| Nemotron tool calling | Operational via structured adapter | Nemotron receives the canonical catalog and selects validated JSON `tool_call` entries; native provider function-calling remains unclaimed. |
| Website MCP server/client | Operational adapter | `/api/orb/website-tools/catalog`, `/invoke`, and correlated `/result` endpoints expose the website-scoped `website-mcp-adapter.v1` protocol without desktop authority. |
| Canonical Tool Runtime / website capabilities | Partial, 14 registered | The registry covers page, knowledge, navigation, target/pointer, scroll, demo, media, speech, listening, and session capabilities; the broader 86-capability target is not claimed. |
| MORB Pointer Runtime | Partial | Website pointer resolver/controller is operational; original MORB runtime is only in the preserved handoff, not connected. |
| Motion Runtime | Operational (website adaptation) | `WebsiteFloatingOrb` owns movement, travel, nudge and pointing presentation. |
| Original state machine/lifecycle/router | Reference only | CALI implementations are outside the authoritative repo and desktop-specific. |
| Hands-free voice interaction | Partial | Browser capture and Voice Studio STT path exist; continuous VAD/echo suppression is not independently verified. |
| Product demonstration | Operational | Existing demo/tour controller and browser validation assets remain intact. |
| Homepage video presentation | Operational / existing | Existing homepage media and prerendered build retained. |
| Customer data and production services | Preserved | Customer DB and services were not migrated or overwritten. |
| End-to-end production verification | Partial | Server-side authorization, correlation, schema validation, and continuation are implemented; physical browser completion still requires an attached browser run. |

## Explicit blockers

The website adapter intentionally exposes only public browser capabilities. Pointer animation completion, original MORB/CALI lifecycle behavior, and physical browser acceptance remain separately unverified and are not represented as complete.
