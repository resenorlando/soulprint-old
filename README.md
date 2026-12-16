# Soulprint

**Share the connection, not the data.** Soulprint discovers common ground from approved interests and sends independent candidate-scoring jobs to Modal to find a meeting both people can make.

Built for the Modal General Track. In this fictional demo, Nia and Jo are strangers who saved the same beginner pottery video but never tried pottery. Soulprint helps them find a class without swapping histories, schedules, or budget ceilings. The agent proposes Kiln's beginner wheel-throwing taster in London on Thursday at 18:30 for £25 each. When Kiln is cancelled in the demo, the agent proposes a hand-building session at Clay Club and asks both people to approve it.

## Try it

From the repo root, with Python 3.10 or newer (3.11+ recommended for Modal):

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m soulprint.demo --local
python -m pytest -q
```

No credentials are needed for the local run. It uses the same scorer as the Modal worker and prints the shortlist, returned utilities, selected plan, approval and replan. Default approvals are scripted **demo decisions**; add `--interactive` to answer each consent prompt yourself.

To run the scorer on Modal, authenticate the CLI and run:

```sh
modal setup
modal run soulprint/app.py
```

The agent uses deterministic tag matching by default. To opt into Claude shortlisting, set `ANTHROPIC_API_KEY` in the caller's environment before running either command; set `SOULPRINT_CLAUDE_MODEL` to override the default model. If the request fails or the returned IDs are invalid, the agent falls back to deterministic tag matching.

## How it works

```mermaid
flowchart LR
    A["Nia: approved IDs"] --> D["Local per-run HMAC and overlap"]
    B["Jo: approved IDs"] --> D
    D -->|"Both consent to compare"| C["Shared count"]
    C -->|"Both consent to reveal"| H["Allowed shared hook"]
    H --> S["Agent shortlists catalog candidates"]
    S --> P["Caller prepares per-candidate constraint signals"]
    P -->|"Parallel starmap"| W["Modal: one scoring invocation per candidate"]
    W -->|"Feasibility and two utilities"| N["Caller maximizes utility product"]
    N --> O["Both approve the proposed plan"]
    O --> F["Demo acceptance only"]
    F -->|"Simulated cancellation; exclude old ID"| S
```

### What runs on Modal

The caller decides which catalog entries to evaluate and reduces each participant's budget, free windows and travel limits into candidate-specific checks. The `score_candidate` Modal function receives one candidate ID and two signal bundles, independently computes each person's utility, and returns the ID, feasibility and both scores. The caller dispatches one invocation per candidate using `starmap`, discards vetoed options and picks the feasible candidate with the largest Nash product, `U_A × U_B`. After a simulated cancellation the agent repeats the process and requests fresh approval.

### Live run

`modal run soulprint/app.py` completed on Modal using **fictional demo data** and scripted approvals. Here is the demo trace, including both batches of worker results and the recovery after the class cancellation:

```text
Soulprint | FICTIONAL DEMO DATA | Nia + Jo | Modal
[consent] scripted demo responses; use --interactive to decide
[consent] compare approved items: Nia=yes, Jo=yes
[overlap] 1 shared approved item; no item IDs disclosed
[consent] reveal approved hooks: Nia=yes, Jo=yes
[overlap] released hook: beginner pottery video
[agent] deterministic tag matching: clay-club, form, kiln, loop
[Modal] dispatch 4 score_candidate job(s), one per candidate
[Modal] clay-club: feasible=True, U_A=4, U_B=4, product=16
[Modal] form: feasible=False, U_A=0, U_B=6, product=0
[Modal] kiln: feasible=True, U_A=7, U_B=6, product=42
[Modal] loop: feasible=False, U_A=0, U_B=0, product=0
[agent] Nash winner: Kiln — beginner wheel-throwing taster | London, Thursday 18:30 | £25 each
[consent] plan kiln: Nia=yes, Jo=yes
[plan] accepted in this demo: kiln (no reservation created)
[disruption] simulated class cancellation: kiln; replanning requires fresh approval
[agent] deterministic tag matching: clay-club, form, loop
[Modal] dispatch 3 score_candidate job(s), one per candidate
[Modal] clay-club: feasible=True, U_A=4, U_B=4, product=16
[Modal] form: feasible=False, U_A=0, U_B=6, product=0
[Modal] loop: feasible=False, U_A=0, U_B=0, product=0
[agent] Nash winner: Clay Club — hand-building session | London, Friday 19:00 | £18 each
[consent] plan clay-club: Nia=yes, Jo=yes
[plan] accepted in this demo: clay-club (no reservation created)
```

[Modal run dashboard](https://modal.com/apps/banana-ccv/main/ap-Ky1bNturplK9tEAQTBrPWp) (requires workspace access). No reservation was created.

### What stays local

The matching key, blinded sets, original item IDs, availability windows, budget ceilings and travel estimates are not sent to Modal or Claude. Claude receives the released hook and eligible fictional listings; Modal sees per-candidate checks and preference signals, which can still leak information. The overlap demo uses HMAC in a single trusted process, **not production private set intersection**. The sample runs do not create real reservations, calendar entries or provider confirmations. See the [protocol and threat model](docs/ARCHITECTURE.md).

## Project structure

| Path | Responsibility |
| --- | --- |
| `soulprint/overlap.py` | Local blinding, overlap count and consent-gated hook |
| `soulprint/agent.py` | Shortlist policy and optional Claude adapter |
| `soulprint/scoring.py` | Per-candidate signals, independent utilities and Nash selection |
| `soulprint/demo.py`, `soulprint/app.py` | Local CLI and Modal worker entry point |
| `demo_data/` | Clearly labelled fictional London scenario |
| `tests/` | Overlap, feasibility, selection, shortlisting and replanning checks |
| `docs/ARCHITECTURE.md` | Data flow, worker contract and threat model |

## Roadmap

- Audited two-party PSI, separately authenticated consent, and anti-probing controls.
- 1soul integration for permissioned agent handoff.
- Google Calendar FreeBusy and Cal.com for minimal availability and explicit, verified booking.
- Explore Stardive for tightly scoped execution after approval, never for handling raw histories.

[MIT License](LICENSE)
