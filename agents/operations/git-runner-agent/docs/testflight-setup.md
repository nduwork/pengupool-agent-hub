# TestFlight setup — moved

All TestFlight keychain/signing context is owned by the shared action repo:

- **Setup guide (canonical):**
  https://github.com/nduworker/testflight-keychain/blob/main/docs/testflight-setup.md
- **Machine-side interface contract (watcher ↔ action):**
  https://github.com/nduworker/testflight-keychain/blob/main/docs/machine-health-interface.md

That repo owns `nduworker/testflight-keychain@v1`, the keychain lock contract
(`~/Library/Keychains/.testflight-keychain.lock`), host-death recovery, and
keychain hygiene. Route TestFlight keychain/signing questions there.

This repo (`runner-agent`, formerly `git-runners-setup`) owns the **runner fleet and generic machine
health**: runner registration/start/stop, the runner-stats JSON, and the
boot-time watcher (`machine_health.sh`). The watcher's keychain check is generic —
it consumes the action's naming/lock contract (documented in the interface above)
but carries no TestFlight semantics. See `./machine_health.sh repair`.
