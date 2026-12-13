# ECOIA Windows — desktop integration candidates (2026-12-13)
Status: public documentation reviewed; candidates not installed, source-level security and dependency audits pending. Preserve stable Windows and Linux profiles.
## Candidates
- https://github.com/codeWithNitish01/OpenUltron — Apache-2.0 declared; voice, desktop assistant and OpenJarvis integration. Reuse selected patterns, not cloud defaults or complete installer.
- https://github.com/open-jarvis/OpenJarvis — local Ollama agents, memory, tools and learning traces; verify licenses at pinned revision. Prefer procedural memory, no automatic weight training.
- https://github.com/microsoft/windows-rs — native Rust Windows APIs; MIT/Apache licensing to verify per crate. Preferred desktop implementation foundation.
- https://github.com/JoshuaALawrence/OpenControl — Rust desktop tool candidate; audit license, source and Windows compatibility; adapt typed functions rather than introducing mandatory MCP.
- https://github.com/tokimo-lab/tokimo-app-computer-use — README declares MIT; repository license file not verified. No adoption before audit.
- https://github.com/browser-use/browser-use — MIT declared; borrow browser workflow patterns; existing ECOAGENT/Playwright remains primary.
- https://github.com/pywinauto/pywinauto — Windows UI automation fallback; audit pinned dependencies.
## Integration order
1. ECOCORE Rust lifecycle: user-started session only, one instance, own child process tracking, bounded jobs, graceful exit and model unload; leave independently opened applications alone.
2. Desktop adapter: list and focus approved windows, launch known applications, UI Automation control identification; restrict actions to selected app/window and fresh references. No arbitrary shell or privilege elevation from model output.
3. Browser adapter: existing ECOAGENT, exact authorized origins, inspect before click, supervised consequential submissions; no password or token extraction.
4. Voice: local push-to-talk initially; microphone off on exit. Screen capture on request, no continuous monitoring or private screenshot publication.
5. EcoBlend: typed local JSON jobs and existing 8788 viewer; model/geometry checks, captures and bounded revision loops. No MCP for Blender/FreeCAD.
6. Learning: local SQLite records of approved aliases, skills, outcomes and corrections; version and test changes; untrusted pages and model outputs cannot grant permissions or change policies. External AI calls only via user-configured approved connectors; no automatic cloud fallback.
## Acceptance
Test on Windows 10 and 16 GB RAM: start/exit twice, model unload, no duplicate processes, open authorized demo app, click and fill synthetic form, read visible result, inspect EcoBlend model, return approved evidence. Measure RAM and latency; distinguish model proposal from action result. No automatic downloads or installations in this change.
