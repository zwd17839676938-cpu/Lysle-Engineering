# R7 integration and failure boundaries

- AnythingLLM R6: native image build passed; container exit 1 during startup; original run did not retain container stdout/stderr. Native Compose logs now collected before cleanup; rerun 48128978506 pending. Root cause not yet confirmed. Keep SYS_ADMIN removed and loopback-only port binding.
- R7 inference uses pinned Qwen GGUF with published SHA256 and existing Linux server binary, loopback only, synthetic prompt; does not yet test AnythingLLM or Android.
- Security: upstream OPA-Envoy allow/deny tests only. Pinned quick_start preserved as evidence, not enabled: demo secrets/roles, mutable images and NET_ADMIN are not approved. Production identity, fail-closed gateway and OS bypass prevention require separate integration tests.
- Android: SDK terms consent is an explicit manual workflow input defaulting false, no implicit acceptance or APK claim.
- Build artifact retention is 7 days; permanent source acquisition and dependency licensing remain unfinished. No Owner data or production credentials used.
