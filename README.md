# OEL — Cloud Cost and Capacity Analysis Toolkit
Version 0.1.0-alpha.1 | Companion to BOOK72
Author: İzzettin Orhan | Orhan Engineering Labs

A small, provider-neutral, reproducible educational project for understanding cloud economics. Current implementation: linear cost decomposition, per-unit cost, a teaching CSV importer and invoice reconciliation, graduated tariffs, interval commitments, pooled unit costs, workload-mix decomposition, revision-aware synthetic JSONL ingestion, ownership coverage auditing, signed minor-unit allocation and synthetic cost-attribution reconciliation. No external dependency; Python 3.10+ (tested with 3.12.16). No credentials, live cloud access, billing API, or charges are required.

From this directory run:

    python examples.py
    python -m unittest discover -s tests -v

The data in data/invoice.csv are fictitious and denominated in USD. The simplified teaching schema is not FOCUS compliant. The importer validates currency-code syntax but does not resolve it against an ISO currency registry. The laboratory assumes globally unique identifiers within a dataset. Decimal precision is governed by the active context (28 significant digits by default), so larger or more precise amounts demand additional precision controls. Costs are not independent proofs of service or account ownership. No claims of production readiness or official accounting accuracy are made.

The educational modules are released under the MIT License; see LICENSE and NOTICE. This is an educational pre-release, not production-ready software. The book, manuscript, EPUB, cover, and other book assets are not included or licensed by this repository.

**Premium Knowledge. Accessible Prices.**

## Quick start

Download the versioned ZIP from Releases when published, or clone the repository. Extract it, open a terminal in the project root, and run `python --version`, `python examples.py`, `python capstone.py`, and `python -m unittest discover -s tests -v`. Substitute `python3` on systems using that executable name. No package installation is required. Python 3.10+ is the declared minimum; the release was tested on Python 3.12.16 only.

## Scope and laboratory map

Pricing and unit metrics: pricing.py supports cumulative graduated bounds, an unbounded final tier, a fixed fee, minimum total and synthetic fixed-quantity interval entitlements (no carryover). It does not implement actual provider pricing, volume discounts, contract eligibility, taxes, currency conversion or billing granularity. unitmetrics.py pools named cohort costs and outcomes; an absent denominator yields None, and zero-outcome or mismatched cohort comparisons are rejected for decomposition. Finite precision can create a small reconciliation residual; it is reported rather than hidden. Inputs must describe consistent monetary and temporal scope; the modules do not infer that scope automatically.


Ingestion and ownership: ingestion.py uses an explicit provider/account/charge identifier plus revision contract. It rejects conflicting payloads at any revision, normalizes timezone-bearing timestamps to UTC, keeps signed cost and separates totals by currency. There are no actual provider adapters, deletion tombstones, real invoice-authority controls, split-interval prorating, durable snapshot publication or FOCUS conformance assertions. Callers must select a consistent cost basis and relevant input scope. ownership.py checks required metadata and one validity interval per owner, using charge start as reference. It retains unresolved amounts and separates positive coverage from net amounts by currency. It cannot prove allocation correctness or validate other tag values against a real organization.


Allocation: allocation.py uses integer quota and remainder arithmetic, with stable lexicographic tie breaking and signed symmetry. allocation_ledger.py requires exactly one rule per source origin; shared rules need an explicit driver completeness claim, which is not independently verified by the code. Central and unresolved charges are retained. Reconciliation checks source and allocated amounts against independent controls and per-origin identity and totals. It does not validate provider invoice authority, currency exponents, financial approvals, whether drivers are correct or whether external entries' policy metadata is authentic. No financial posting integration exists.

Cumulative Project 1: run python allocation_project.py (or supply a fixture path). data/allocation_case.json provides synthetic source minor-unit amounts, separately specified controls and two allocation policies. Run from the toolkit directory. The project reuses integer allocation and reconciliation; it starts from curated source rows, not directly from the revision-ingestion adapter. It reports internal policy deltas, not realized provider savings. A failed control causes a nonzero exit.

Forecasting (CH9–10): run python forecast_lab.py. forecast.py validates ordered daily observations, implements last-value, trailing average and repeating seasonal forecasts, fixed-horizon rolling-origin scoring, and synthetic workload-to-cost scenarios and ordered bridges. It does not restore as-issued historical snapshots, validate statistical intervals, use live tariffs, or enforce capacity constraints. Decimal arithmetic uses the active context.

Planning (CH11–12): run python planning_lab.py. planning.py implements fixed-horizon historical errors, an empirical absolute-error radius (nearest rank, no predictive coverage guarantee), separate band evaluation, a time-phased budget view and once-per-signal alert key selection. The caller must establish data completeness, cost basis, issue-time provenance and persist per-budget/per-period/per-threshold-policy delivery keys. No cloud integration, funding authority, production spending enforcement, external delivery or statistical calibration claim.

Project 2 (CH13): python planning_project.py reads a fictional revisioned planning fixture, validates selected scope and complete group totals, compares forecast errors and grouped deviations, and prints budget views and candidate alerts for complete actual revisions. No cause inference, provider adapter, authentication of controls, persistent alert state or delivery. CH14: python capacity_lab.py evaluates idealized steady-stage outcome capacity, whole-replica requirements and selected hourly replica cost. It assumes stable ratios, homogeneous linear scale and supplied safe rates; no actual load testing, queue or failure modeling.

CH15–16: python queue_lab.py compares smooth and burst traces, then evaluates five synthetic worker configurations under common latency, deadline and memory constraints. queue_model.py computes FCFS timing for finite traces with unbounded waiting and drains all jobs; rightsizing.py ranks feasible candidates before failed ones, using fixed full-period replica cost. No production measurements, queue limits, cancellation, failures, autoscaling or commercial billing integration. Candidate-specific service durations and memory constraints are supplied inputs, not measured resource benchmarks.

CH17–18: python elasticity_lab.py compares fixed and elastic resource trajectories including observation lag, pending workers, startup, backlog and downscale hold; then evaluates immediate ready capacity under specified domain losses and a simplified matching reservation charge. Fluid workload, deterministic startup, instant removal and synthetic rates. No actual provider automation, instance launches, real availability probability, recovery timing or commercial contract validation.

CH19: python capacity_project.py executes cumulative Project 3 using data/capacity_case.json; capacity_plan.py evaluates dated additions, deterministic lead times, domain-loss scenarios and a selected budget, charging ready workers only. No cloud provisioning, actual deployment, authorization, recovery tests or queue/latency validation. CH20: python commitment_lab.py compares fixed-quantity commitment portfolios in disjoint pools and matched horizons, reusing pricing.py. No provider contract execution, spend commitment, sharing, overlapping benefit ordering, upfront cost or actual purchase.

CH21–22: python resource_lab.py compares residence, minimum-duration, retrieval, operations and directed-transfer components; then homogeneous invocation duration quantization and capacity-block pricing with an affine crossover. All prices, meter boundaries and performance/block-capacity assumptions are synthetic. No provider billing data, storage operations, lifecycle enforcement, cloud execution, actual tariff rounding or capacity measurement.

CH23–24: python kube_lab.py demonstrates aligned synthetic node CPU and memory pools split by request or max(request,use), explicit idle and overhead, and static two-resource first-fit placement with optional allowed zones. Not an OpenCost implementation or kube-scheduler simulator. No actual cluster, metering, eviction, dynamic migration, topology spread or node removal. Occupied cost is not a billing result.

CH25: python kube_project.py compares three finite scaling policies with explicit delays, synthetic costs and feasibility thresholds. No live Kubernetes, scheduling simulation, independent pod downscaling, cancellation, failure or provider billing. CH26: python telemetry_lab.py demonstrates revision-aware snapshots at three cutoffs, withholding ratios for incomplete inputs and zero denominators. Common scope, expected keys and completeness are externally supplied; no collector or durable store.

CH27–28: python governance_lab.py evaluates a local, scoped, version-bound cost exception and a conditional linear counterfactual bridge. No authenticated identities, deployment enforcement, reservation, live invoices, accounting posting or causal inference. Claim overlap checking assumes independently established pool identities and compatible scope.

CH29–30: python capstone.py loads data/meridian_capstone.json and joins existing allocation, forecast, capacity, policy, telemetry and benefit modules. Three reporting cutoffs and failure-path tests are reproducible locally. All data and approvals are synthetic; no invoice, identity, live infrastructure or actual savings validation.
