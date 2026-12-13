# Windows: instance reuse and ECOAGENT control
Status: launcher candidate published; Windows runtime and browser control not yet verified.
Keep release/windows-v0925 and stable_release.json unchanged. Linux remains independent.
## Launcher
Use a per-user Windows mutex, verify existing EcoBlend HTTP identities, reuse healthy services without opening duplicate tabs. Partial startup or unknown port owner must fail safely. Existing candidate does not focus Chrome tabs, repair missing painter, or deduplicate stale tabs after a full restart. Test two simultaneous launches, repeat launch, foreign port conflict, partial failure and normal shutdown before promotion.
## ECOAGENT
Implement in ECOAGENT's Windows repository, not as a second browser agent. Reuse the existing local connector instance and browser profile. A local operator registers exact loopback origins (HTTP or HTTPS, port configurable), with application identity, allowed operations, expiry and revocation. No wildcard access, public tunnel, credential capture, arbitrary JavaScript or filesystem commands. Reject redirects outside authorized origin.
Use typed inspect, focus tab, navigate, click, fill, scroll and capture operations. Discover existing tabs by normalized origin and route; prefer existing tab; open only when missing. Never close unrelated tabs. Require local approval for consequential actions and private image sharing. Log operation and result without form secrets.
## Acceptance
On Windows verify ECOAGENT second launch reuses instance; EcoBlend second launch adds no tabs or servers; inspect and click a harmless demo control at approved local origin; fill synthetic text and read back; then click EcoBlend framing/front/iso and capture an approved nonprivate demo model. Record actual results. Verify unapproved port and redirects denied. No claim of control until end-to-end test passes.
