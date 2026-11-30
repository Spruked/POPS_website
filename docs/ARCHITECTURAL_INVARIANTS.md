# POPS architectural invariants

These invariants apply to every future intelligence, lifecycle, and browser-tool change:

1. Behavioral freedom is configurable. Pops may reason independently, choose depth, initiate authorized website actions, and continue a conversation without arbitrary conversational throttles.
2. Epistemic governance is immutable. TPC, the Correspondence Engine, and Doctrine v1 remain foundational sources of truth, provenance, and interpretation. They may guide behavior without being turned into an unnecessary permission wall.
3. No provider adapter, browser tool, fallback model, or lifecycle shortcut may disable, bypass, substitute for, or silently downgrade those foundations.
4. Website execution remains scoped to public visitor experience. Governance must distinguish known facts, retrieved evidence, inference, and uncertainty.

The current website runtime preserves the supplied AIMS/public-memory provenance and canonical inculcation. `backend/epistemic_governance.py` is the connected website boundary: it carries the three required governance identities into every inference and reports them as unavailable when their authoritative interfaces are absent, rather than pretending a substitute implementation was consulted.
