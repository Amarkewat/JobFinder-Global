# Local engine boundary

`contracts.py` defines types for discovery, extraction and review. These are interfaces only. This folder has no worker entry point. Current scanning and scheduling use the [backend modules](../docs/ARCHITECTURE.md). A future worker can import the file with this folder on the Python path.

Before any future fetch, call `backend.app.safety.review_target` against an enabled site, then `resolve_public` on the returned URL. Supply the reviewed URL and approved addresses to a pinned transport. Respect the scope of the grant and website restrictions. A Target instance alone conveys no authority. Follow [SECURITY](../docs/SECURITY.md) before adding transport code.

Return validated drafts through the normal job service. Keep job verification and publication decisions separate.
