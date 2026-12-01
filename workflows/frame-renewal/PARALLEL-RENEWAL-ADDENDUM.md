# Parallel renewal authorization — 25 November 2026

The user authorized one task per collection frame **once the compact pilot's
process is validated**, with **100 Meshy credits maximum per frame**. The stated
interpretation counts existing spending: each of the eight frames has spent 25
and has 75 remaining. The aggregate ceiling is 800, with 200 already spent and
600 available. This supersedes the earlier 200-total cap prospectively; no
transactions or previous authorization records were reset.

The live authority is `meshy-credit-ledger.json`, schema 2. The exact user request
and migration evidence are in `authorizations/2026-11-25-per-frame-100.json` and
`authorizations/2026-11-25-ledger-migration.json`. Recompute live balances before
every paid operation. No frame may borrow another frame's allocation. The
compact pilot's earlier user-operated work is outside this eight-frame ledger;
this update is not a new pilot spending allocation.

`source/frame_meshy_budget.py` enforces both frame and campaign caps under a
shared file lock with atomic writes. Unknown/submitted charges remain held.
Verified overcharges must be recorded honestly and stop further reservations;
they must never disappear to make the ledger fit. Its 16 tests include
independent-process races, uncertainty, duplicate submissions and preservation
of the actual prior transaction history, using temporary ledgers only.

Eight isolated task packets are queued in `parallel-frame-queue/INDEX.json`.
They have **not** been spawned or spent against this new allocation. Root must
first bind the validated, nonregressed pilot process and required role reviews.
Run parallel batches within the available subagent limit and leave capacity for
independent critics. Each author owns one frame workspace and cannot approve
their own failed criterion. Shared guides/ledgers remain root-owned.

Reuse each existing generation before buying more. Authors prepare fully
expanded prompts, input hashes, parameters and quoted cost; root coordinates
paid actions in the built-in browser, one separate Meshy chat per design, to
avoid shared-tab/native-control races. Reserve before submitting and settle
against actual charge evidence. A timeout is not proof of failure or a refund.

This is development authorization. Printing remains on hold, publication is
separate, and every exact front/back pair needs its own geometry, appearance,
fit and actual native-path checks. No pilot coordinate, rear-strip exception or
approval transfers by design name. Read the reviewed
`docs/FRAME-RENEWAL-PLAYBOOK.md` for the method and exact prompt templates; its
frozen 200-credit snapshot is historical, and this newer authorization controls.
