# TRK-STAGE-A R113 — early skeleton and caller map (Coder finding, decides nothing)

Labels: REAL = the actual SIM class/function on the traced run; SIM_PORT = an explicit injected SIM port (supplied by the test fixture only); OMITTED = not built or not reached. SIMULATION only; `qualified` False.

| Item (Trading Bot 74 R113 brief) | Defect reproduced at R112 f25ca569 | Caller / effect | Label |
|---|---|---|---|
| 1 V6 delivery | `SP.enter` with a raw `response_gate` returning True and `principals` with empty children (no `settled_parent`) ended COMPLETE_VERIFIED with zero parents saved, on paired and solo; a declaration edited at `legML_done` completed and was refused only later by `verify_stored` | `sim_strict_profile.enter`, `SettledParent`, `Feed._integrity` | REAL + SIM_PORT (registry, policy authority, children) |
| 2 daily/native | `snapshot_gate` accepted whitespace due ids on all six; a missing fifth bar of twelve still issued LAST (lookback one); LAST v1 at identical close/price/availability/raw_ref had identical value_id and downstream_ref on D1/W1/MN1 | `sim_native_schedule.snapshot_gate`, `sim_daily_package.build` | SIM (synthetic, package level only) |
| 2 six-native runtime path | `REG()` still refuses D1 W1 MN1; no connected caller of the six-stream helpers | Tracker, Composer, recipients, storage, reopen, report | OMITTED |
| 3 package/ledger | `demand` FW=None raised TypeError; a `required` iterator returned a package with empty issued; strict ledgers without a verifier showed H1_LAST used with no label | `sim_daily_package.build`, `ConsumerLedger.account` | SIM (synthetic) |
| 4 recall (MR09-13 evidence) | blank requester/authority and no parent ids accepted even as supersession; patterns 1011/1101/1001 hid later evidence | `RecallRegister` | SIM (synthetic); Tracker/Composer scope only, Health owns incidents |
| 5 stale pointers | README and checklist pointed at #409 / section 6 | docs | docs |
| 02a/02b, 04/13 durable incident, 12, 14, 30-33, process restart, concurrent takeover, stale writer, publication/recovery, Health | not reached | — | OMITTED |
