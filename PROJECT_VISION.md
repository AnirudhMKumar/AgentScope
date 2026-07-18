# Project Vision

## Vision statement

AgentScope will make AI coding-agent behavior inspectable, reviewable, and comparable by connecting runtime evidence to code-quality judgments and evaluation results in one auditable platform.

## Problem

AI coding agents can issue commands, edit files, call tools, run tests, and make confident claims, but their final output alone does not explain what happened. Existing workflows often separate telemetry, code review, and evaluation. That separation makes it difficult to identify causal failures, verify claims, compare configurations fairly, or reproduce an outcome.

## Proposed solution

AgentScope uses the observability module as a shared evidence layer:

- normalized events reconstruct what an agent did and in what order;
- review rules and later analyzers cite those events, code context, and test evidence;
- benchmark metrics derive from the same immutable session evidence;
- human accept/reject decisions are preserved alongside automated confidence.

The system begins as a modular monolith to keep deployment and development manageable for a four-person team while preserving boundaries that can be extracted later if scale justifies it.

## Intended users

- engineering students and researchers evaluating coding agents;
- developers debugging agent behavior;
- reviewers validating AI-generated code and claims;
- project supervisors inspecting reproducible experimental evidence.

## Outcomes

AgentScope should enable a user to:

1. inspect a complete, ordered agent session;
2. trace a claim or code change back to supporting runtime evidence;
3. accept or reject a review finding without erasing its audit history;
4. compare controlled agent runs using explainable metrics;
5. reproduce an evaluation from recorded configuration, seed, and evidence.

## Product principles

- **Evidence-backed:** every alert, finding, metric, and score cites source evidence.
- **Deterministic first:** the MVP uses a simulator, explicit rules, and a fixed formula.
- **Normalized, not vendor-bound:** integrations translate source-specific records into a stable event contract.
- **Human-accountable:** confidence supports decisions; it does not replace them.
- **Privacy-aware:** capture should be configurable, redactable, and governed before real repositories are observed.
- **Reproducible:** benchmark inputs, configuration, versions, seed, and scoring method are recorded.
- **Incremental:** asynchronous infrastructure and advanced intelligence are added only when justified.

## Success criteria

### MVP success

- one deterministic scenario can be run repeatedly with the same ordered event semantics;
- all submitted events are validated, persisted, and visible in a timeline;
- the contradiction rule cites the exact claim and failed-test events;
- the benchmark score can be recalculated from stored evidence;
- automated tests cover the vertical slice and a documented manual demonstration succeeds.

### Longer-term success

- at least one real coding agent is integrated through a one-tool adapter;
- review precision, recall, confidence calibration, and human acceptance are measured;
- benchmark runs are reproducible and configurations can be compared fairly;
- capture overhead, reliability, and privacy controls are evaluated empirically.

## Non-goals for the initial project stage

AgentScope is not initially a general-purpose APM product, a full Git hosting platform, an autonomous merge authority, a production multi-tenant SaaS, or a universal benchmark for every agent framework.

## Research questions

1. How effectively can normalized trace evidence explain failures in coding-agent sessions?
2. Does evidence-backed verification reduce false or unsupported AI review claims?
3. Which trace-derived metrics best explain differences between agent configurations?
4. What observability overhead is acceptable for reproducible evaluation?
