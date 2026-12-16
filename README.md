# Soulprint

**Share the connection, not the data.**

Soulprint finds the unexpected interest two people have in common and gives their agents the job of turning it into a meeting they'd both say yes to.

**Modal General Track** · [See the live run](#live-run) · [Explore the architecture vision](#architecture-vision) · [Run the prototype](#quickstart)

## A reason to meet, not another profile

Two strangers in London independently save *Adele — Live at the Royal Albert Hall*, a real concert film. Neither would necessarily put it on a profile. But “Want to see the concert film on Thursday?” is a better opening than “We both like music,” and it gives them something to do together. The London screenings below are fictional demo listings; Soulprint is not affiliated with Adele or the Royal Albert Hall.

Most profiles make people summarise themselves in broad categories, while the details that make a connection distinctive sit in separate watchlists, bookmarks and recaps. Exchanging entire histories would solve the wrong problem. And even after a good match, somebody still has to find an event, compare schedules, negotiate the cost and restart the conversation if it falls through.

The relationship-science motivation is modest: [research on friendship formation](https://doi.org/10.1177/0265407518761225) links time spent together and shared activities with growing closeness. Soulprint doesn't attempt to predict friendship or attraction. It lowers the effort of taking a first step: **discover meaningful common ground while learning less about the individuals themselves**. The same pattern could work for film clubs, niche games and communities assembling in person: one overlap becomes a concrete invitation, not a score about who you are.

## Built in this hackathon

The public prototype runs a **fictional concert-film screening scenario** end to end, from approved picks to a newly approved fallback plan. It runs locally without credentials and uses real Modal functions in cloud mode.

- **Discover and reveal separately.** The CLI applies per-run HMAC-SHA-256 blinding and compares approved IDs in one trusted process. Both sample participants approve the comparison before a count is shown. Both approve reveal before an allowlisted label is released. This is **not** distributed private set intersection.
- **Choose work and fan it out.** The caller shortlists relevant catalog entries through deterministic tag matching or an optional Claude adapter. On Modal, `score_candidate.starmap` dispatches one scoring invocation per shortlisted entry. The verified run used deterministic shortlisting.
- **Negotiate and recover.** Each side can veto a candidate independently. The caller chooses the feasible plan with the largest utility product, asks for both approvals, then simulates a screening cancellation. It excludes that screening, fans out again, and asks both people to approve the replacement.
- **What isn't live.** Bookings and identity reveal are not implemented. Approvals in the recorded run are scripted; interactive mode collects two decisions in one terminal, not from authenticated devices. The documentary or staged second-overlap concept, if shown in the film, is illustrative UI only. There is no search-history importer, second comparison round, trained utility model, or live calendar or booking integration.

## Why Modal

The General Track asks for a real task and a clear trace of **what the agent decides, what runs on Modal, and what comes back**. We give the agent a concrete assignment: find and recover a meeting that two people with different budgets, schedules and travel constraints can both make.

| Rubric step | What the judge can inspect |
| --- | --- |
| **What the agent decides** | Use the released hook to shortlist four screenings from a fictional catalog. After cancellation, remove Relay from consideration and shortlist the three remaining screenings. |
| **What runs on Modal** | One stateless invocation of `score_candidate` per shortlisted screening. Its inputs are a candidate ID and two sets of candidate-specific budget, availability and reachability flags, format ratings and short-trip flags. It never receives item histories or complete calendars. |
| **What comes back** | Candidate ID, mutual feasibility, and one utility per participant. Relay wins with 7 × 6 = 42; after cancellation, Vault wins with 4 × 4 = 16. These are fixture utilities, not benchmarks or measures of compatibility. |
| **What happens next** | The caller makes the Nash choice and asks both people for a new approval. The first approval doesn't carry over, and the demo creates no reservation. |

Scoring different candidates is independent, so the work maps cleanly onto Modal functions and can run concurrently without a coordinator inside each worker. The same pure scorer runs locally. This demo does **not** establish a cloud speedup for basic arithmetic; the fan-out is useful when each candidate needs heavier retrieval, accessibility or transit checks, or model inference. Modal lets those bursts scale without a permanently provisioned worker fleet, and its container boundary separates scoring from the local discovery and consent path. Container isolation is not a promise that cloud code or operators can't see the inputs the worker receives.

## Live run

`modal run soulprint/app.py` completed on Modal using **fictional demo data** and scripted approvals. Here is the demo trace, including both batches of worker results and the recovery after the screening cancellation:

```text
Soulprint | FICTIONAL DEMO DATA | Nia + Jo | Modal
[consent] scripted demo responses; use --interactive to decide
[consent] compare approved items: Nia=yes, Jo=yes
[overlap] 1 shared approved item; no item IDs disclosed
[consent] reveal approved hooks: Nia=yes, Jo=yes
[overlap] released hook: Adele — Live at the Royal Albert Hall
[agent] deterministic tag matching: form, loop, relay, vault
[Modal] dispatch 4 score_candidate job(s), one per candidate
[Modal] form: feasible=False, U_A=0, U_B=6, product=0
[Modal] loop: feasible=False, U_A=0, U_B=0, product=0
[Modal] relay: feasible=True, U_A=7, U_B=6, product=42
[Modal] vault: feasible=True, U_A=4, U_B=4, product=16
[agent] Nash winner: Relay — concert film screening | London, Thursday 18:30 | £25 each
[consent] plan relay: Nia=yes, Jo=yes
[plan] accepted in this demo: relay (no reservation created)
[disruption] simulated screening cancellation: relay; replanning requires fresh approval
[agent] deterministic tag matching: form, loop, vault
[Modal] dispatch 3 score_candidate job(s), one per candidate
[Modal] form: feasible=False, U_A=0, U_B=6, product=0
[Modal] loop: feasible=False, U_A=0, U_B=0, product=0
[Modal] vault: feasible=True, U_A=4, U_B=4, product=16
[agent] Nash winner: Vault — basement screening | London, Friday 19:00 | £18 each
[consent] plan vault: Nia=yes, Jo=yes
[plan] accepted in this demo: vault (no reservation created)
```

[Modal run dashboard](https://modal.com/apps/banana-ccv/main/ap-CtdmituPq8LjETfqzcRLjm) (requires workspace access). No reservation was created.

## Architecture vision

**What we'd build with a week:** separate clients, a narrowly scoped coordinator, and an approval-bound path from a shared signal to a verified action. The design below is a target, not a description of today's CLI.

```mermaid
flowchart TD
    A["Nia: on-device picks"] --> P["Two-party private comparison"]
    B["Jo: on-device picks"] --> P
    P --> T["Threshold or coarse overlap signal"]
    T --> R{"Both approve a scoped reveal?"}
    R -->|No| Z["Stop without revealing items"]
    R -->|Yes| H["Approved shared hook"]
    H --> C["Coordinator shortlists public options"]
    C --> L["Two personal agents derive separate constraints"]
    L --> M["Modal: score candidate jobs"]
    M --> N["Coordinator selects feasible Nash winner"]
    N --> Q{"Both approve this exact plan?"}
    Q -->|Yes| K["Book and verify provider receipt"]
    K --> D["Disruption invalidates approval"]
    D --> C
```

1. **Private overlap, then gradual reveal.** People curate public references on their own devices, such as a saved video or artist. An opt-in introduction produces a limited overlap signal, not another person's history or identity. Revealing a specific item, comparing another batch, and revealing identity are distinct permissions. A session can end after any step.
2. **Two agents, two constraint sets.** The coordinator starts from the released hook and a verified public catalog. Each personal agent applies its own budget, travel, availability and accessibility rules. Instead of negotiating in free text or shipping full profiles, agents produce bounded candidate-specific signals. A hard constraint is a veto, not a small score penalty.
3. **A plan both people can live with.** For mutually feasible candidates, select the maximum of `(U_A - d_A) × (U_B - d_B)`, where each disagreement baseline is what that person gets without a plan. The prototype uses zero baselines and deterministic tie-breaking by ID. In a deployed system, scores have to mean something within each person's decision context; the product rewards mutual benefit under those assumptions, not universal fairness.
4. **Approve, book, verify, recover.** Bind approval to the exact candidate, time, cost and attendees, with an expiry. Give a restricted connector only the fields needed for that booking; use an idempotency key and verify receipt before claiming success. A cancellation, price change or expired approval invalidates that plan. The agents can suggest a replacement but must ask again before committing.

### A custom utility model on Modal — proposed

The scorer today is a transparent hand-written baseline. With consented preference data, we'd train a small **experience ranker**, not a model that predicts romantic compatibility. It would take public candidate metadata and bounded preference features, then score how appealing an already-feasible plan is to each participant. Explicit pairwise choices and optional post-event feedback would make better initial training signals than whether a user clicked on a profile. Hard budget, timing, accessibility and approval checks stay outside the model.

- **Train:** use a reproducible Modal GPU job to fine-tune a small base ranker on synthetic examples first and separately opted-in preference pairs as they become available. Compare it with the heuristic on held-out choices, calibration, and whether it helps both participants, not just the one who already liked the top option. No training or benchmark results are claimed here.
- **Personalise:** start with lightweight, opt-in preference adapters kept on device where practical. A future federated experiment could aggregate client updates without collecting histories. Secure aggregation, clipping and a documented privacy budget would be prerequisites before using aggregate updates for differential privacy; neither federated learning nor differential privacy makes a user's individual model outputs secret.
- **Serve:** batch candidate scoring on Modal as traffic warrants, keeping the jobs stateless and separating model artifacts from user state. Burst parallelism suits irregular match traffic; scale-to-zero suits idle periods. Use GPUs only when the model warrants them. Retain the transparent scorer as a fallback for missing preferences or model failures.

## Privacy: what leaves the device, and why?

**A shared interest isn't shared permission.** The relevant questions are who learns what, at which step, and what they can infer after repeating that step. The privacy design is strongest when the raw data never reaches a service that could later expose it.

| Boundary | Proposed disclosure | What does not cross by default |
| --- | --- | --- |
| Source → local vault | Explicit picks from user-selected exports or public links | Unrestricted account access; search queries; watch timestamps; private URLs, locations and metadata |
| Device ↔ private comparison | Protocol messages and an agreed output, ideally threshold-only | Cleartext items, unmatched item labels and full histories |
| Mutual reveal → coordinator | The specific non-sensitive hook both people cleared | Other matches, private items and identity |
| Personal agents → Modal | Public candidate ID and minimum candidate-specific derived features | Raw history, actual budget ceilings, full calendars and exact travel routes |
| Approved booking → provider | Approved booking fields and required identity/contact details | Match histories and unrelated preferences |

**On-device curation first.** Prefer an allowlist of public, low-sensitivity references to scanning arbitrary history and trying to clean it later. Show people exactly what enters a comparison. Strip timestamps, queries and account metadata. Exclude sensitive categories by default; a classifier can help quarantine uncertain items, but is not a privacy boundary. Keep no central history store and don't train on private picks by default.

**Replace demo HMAC with audited PSI.** Bare hashes of public video IDs are guessable; demo HMAC hides those IDs from someone without the session key but not from a process or participant that holds the key. In a two-device design, evaluate a reviewed elliptic-curve/OPRF-based [private set intersection](https://csrc.nist.gov/Projects/pec/psi) construction with an explicit adversary model. A cardinality-only variant still reveals a count; prefer a threshold or coarse band computed **inside** the protocol where practical, not rounding a detailed result after sending it to a client. Use a separate reveal protocol bound to the committed selections and authenticated consent, with a malicious-secure design review before handling real histories.

**Minimise the execution plane.** A future calendar connector uses [Google Calendar FreeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query), not event titles, attendees or descriptions, and converts windows locally into candidate-fit checks. Modal workers should process only the derived fields they need and keep no preference payloads in app logs or long-lived state. For a more sensitive workload, investigate an attested confidential-compute environment; release decryption keys only after verifying the workload measurement. This is a deployment option to validate, not a property of today's Modal functions. Attestation will not protect against revealing outputs or a compromised client.

| Threat | Design response | Residual risk |
| --- | --- | --- |
| A participant probes for a specific private item | Bind each comparison grant to fixed input sets and a named session; apply thresholds, rate limits, repeat limits and no arbitrary person lookup | Small groups, colluding accounts and adaptive queries still need an abuse model |
| Someone links a signal back to a person | Separate discovery from authenticated identity disclosure; use short-lived session identifiers and minimise metadata | Very rare interests, timing and IP metadata can still identify people |
| A cloud operator sees signals or correlates results | Reduce fields on device; limit retention and logs; consider attested execution when justified | Candidate flags and scores can imply spending, location or availability across repeated jobs |
| A device or a published hook exposes a sensitive pick | Local allowlists, explicit per-hook preview, separate consent and revocation before disclosure | A compromised endpoint can read its own inputs; revocation can't undo what another person already saw |
| A booking tool acts on a misleading listing or stale plan | Check authoritative provider details, use scoped credentials, bind both approvals to the exact plan and require them again after changes | Providers may change or cancel bookings; authenticated receipts are required before reporting success |

See [the prototype's actual data flow and threat model](docs/ARCHITECTURE.md) for where the current trust boundary sits.

## Why this fits the judging rubric

- **A task with a result people can understand.** “Find a screening of the Adele concert film both of us can make, and find another if it falls through” has a clearer success condition than “match compatible people.”
- **Cloud work you can inspect.** The live trace shows the shortlist, four cloud invocations, both sides' results, the decision, and three new invocations on replan. Modal is on the scoring path, not just hosting the UI.
- **Agent decisions and human boundaries.** The agent decides which work is worth running and what to suggest next. People decide what to disclose and whether to accept the proposed plan. The next iteration would extend that same boundary to real bookings.

## Judges' FAQ

| Question | Answer |
| --- | --- |
| Why not just ask people what they like? | Let them do that too. An approved saved item can surface a specific connection they wouldn't think to put in a bio. A hook should help them choose something to do, not rate them as a person. |
| Could someone discover something embarrassing? | The proposed deployment excludes sensitive inputs by default and constrains repeat comparisons. A true positive can still reveal information. That is why threshold disclosure, authenticated consent, and anti-probing controls matter together. |
| Why both cryptography and an agent? | Cryptography answers whether there is common ground with minimal disclosure. The agent uses the released hook to choose actions, handle two independent constraints, and recover when a plan fails. |
| Is the model trained or the booking real? | No. The verified run uses the deterministic scorer, fictional inputs and scripted approvals. The architecture describes how we would add training and real provider actions. |
| Does the product predict compatibility? | No. A utility is about a specific feasible plan, not whether two people should date, become friends, or work together. |

## Roadmap

1. **Prove the privacy boundary.** Build two authenticated clients and a scoped consent transcript; prototype audited PSI on approved sample sets, then test probing, metadata leakage and whether non-matching items can be inferred.
2. **Verify one real action end to end.** Start with FreeBusy-only availability and a Cal.com sandbox booking. Check receipt verification, duplicate suppression and cancellation recovery with renewed consent.
3. **Expand only after the core works.** Add permissioned agent handoff via 1soul, run an opt-in ranker experiment, and evaluate Stardive only for tightly scoped actions after approval—never for browsing private histories.

## Quickstart

From the repo root with Python 3.10+ (3.11+ recommended for Modal):

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m soulprint.demo --local
python -m pytest -q
```

The local demo needs no credentials. Add `--interactive` to supply the two sample participants' decisions yourself. To run the scorer on Modal:

```sh
modal setup
modal run soulprint/app.py
```

Set `ANTHROPIC_API_KEY` on the caller to opt into Claude shortlisting, or leave it unset for the same deterministic path shown in the trace. `SOULPRINT_CLAUDE_MODEL` overrides the default model. A failed request or invalid shortlist falls back to deterministic matching.

## Project structure

| Path | Responsibility |
| --- | --- |
| `soulprint/overlap.py` | Local blinding, overlap count and consent-gated hook |
| `soulprint/agent.py` | Deterministic shortlist and optional Claude adapter |
| `soulprint/scoring.py` | Candidate-specific inputs, independent utilities and Nash selection |
| `soulprint/demo.py`, `soulprint/app.py` | Local CLI and Modal entry point |
| `demo_data/` | Fictional London fixture; no real viewing histories |
| `tests/` | 9 tests covering consent, blinding, feasibility, selection, shortlisting and recovery |
| `docs/ARCHITECTURE.md` | Implemented data flow, worker contract and threat model |

[MIT License](LICENSE)
