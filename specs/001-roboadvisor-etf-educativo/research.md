# Phase 0 Research: RoboAdvisor Educativo de Carteras de ETFs

**Feature**: `001-roboadvisor-etf-educativo` | **Date**: 2026-06-02

This document resolves the open technical decisions for the implementation plan,
with special attention to the explicitly requested investigation: **cobertura
real de ETFs UCITS europeos en la librería de datos de mercado y fallback**.

---

## 1. Market data source: yfinance coverage of European UCITS ETFs

### Decision

Use **yfinance** as the primary read-only price provider, accessed **only via
exchange-suffixed tickers** for UCITS ETFs (Xetra `.DE`, Amsterdam `.AS`, London
`.L`, Milan `.MI`, SIX `.SW`). Hide it behind a `PriceProvider` interface so the
source is swappable, and ship a **fallback provider (Stooq via
`pandas-datareader`) plus a manual CSV import path**. The seed ETF universe in
`data/` MUST store, per ETF, an **ISIN + a curated list of candidate Yahoo
tickers** so the loader can try listings in order until one returns usable data.

### Findings on UCITS coverage

- yfinance is an **unofficial scraper** of Yahoo Finance; there is no contract or
  SLA. It works for personal, read-only use (aligned with Principle III), but its
  reliability is best-effort.
- Yahoo Finance **does list most large UCITS ETFs**, but **only under their local
  exchange listing**, not under a bare US-style symbol. Examples (illustrative,
  to be validated at seed time):
  - iShares Core MSCI World UCITS → `IWDA.AS` (Amsterdam) / `EUNL.DE` (Xetra)
  - Vanguard FTSE All-World UCITS (Acc) → `VWCE.DE` (Xetra) / `VWRA.L` (LSE, USD)
  - iShares Core MSCI EM IMI UCITS → `EIMI.L` / `IS3N.DE`
  - iShares Core Global Aggregate Bond UCITS → `AGGH.MI` / `EUNA.DE`
- **The same fund has multiple listings in different currencies** (EUR on Xetra,
  USD on LSE). Mixing listings would corrupt correlation and volatility math, so
  the universe MUST pin one listing (and its currency) per ETF.

### Known limitations / risks (documented per user request)

1. **Spotty history for younger or thinly-traded UCITS listings** — a `.DE`/`.MI`
   listing may have a shorter usable history than the fund itself. This directly
   triggers the spec's "histórico insuficiente para 10 años" edge case (FR-010):
   the system reports the limitation instead of fabricating values.
2. **Occasional bad/È adjusted OHLC and gaps** — Yahoo sometimes returns wrong
   or missing rows for non-US listings. Mitigation: validation/sanitisation in
   the market layer (drop non-positive prices, flag large gaps) before metrics.
3. **Rate limiting / intermittent failures** — scraping can 4xx/timeout.
   Mitigation: the 24h SQLite cache (below) absorbs most calls; the provider
   retries with backoff and falls back to cache, then to the fallback provider.
4. **Premium-gated long ranges** — some very long historical ranges are gated.
   Our 10-year window is normally available for established listings; where not,
   the "histórico insuficiente" path applies.
5. **No official API / ToS fragility** — acceptable for a local, single-user,
   read-only educational tool; NOT acceptable to redistribute the data.

### Fallback strategy

- **Tier 1 (primary)**: yfinance with the pinned exchange-suffixed ticker.
- **Tier 2 (auto-fallback)**: Stooq via `pandas-datareader` for the same
  instrument where a Stooq symbol is known (stored in the universe seed).
- **Tier 3 (manual)**: user-provided CSV (`date,close`) imported into the cache,
  for ETFs neither source covers adequately.
- The `PriceProvider` interface (`get_prices(ticker, start, end) -> PriceSeries`)
  makes all three interchangeable and keeps the quant layer source-agnostic
  (Principle I / II: isolation of concerns).

### Alternatives considered

- **Alpha Vantage / Twelve Data / EOD Historical Data**: better European
  coverage but require an API key and (for useful limits) a paid plan, and send
  identifiers to a third party. Rejected for v1 to keep zero-config and minimise
  external dependency; the `PriceProvider` interface leaves the door open for v2.
- **Direct Yahoo `download` endpoint without yfinance**: reinvents caching,
  retries, and adjustment handling. Rejected.

---

## 2. Quantitative metric definitions (deterministic layer)

### Decision

- **Returns**: use **daily simple returns** from adjusted close; resample/align
  on common trading days across the portfolio's ETFs (inner join on dates).
- **Retorno esperado**: **arithmetic mean of daily returns × 252** (annualised),
  per the clarification session. Deterministic, pairs with annualised volatility.
- **Volatilidad anualizada**: sample standard deviation of daily returns × √252.
- **Máximo drawdown**: max peak-to-trough decline of the portfolio's cumulative
  return series over the 10-year window.
- **Correlaciones**: Pearson correlation matrix of the ETFs' daily returns.
- **Portfolio series**: weighted by **target model weights** (fixed-weight,
  rebalanced-daily assumption) — this is a model/educational metric, not a live
  holding simulation. Documented explicitly to keep it deterministic and clear.

### Rationale

Standard, textbook, fully deterministic given a fixed price matrix. 252 trading
days is the conventional annualisation factor. All choices are unit-testable with
synthetic price series (Principle IV).

### Alternatives considered

- Log returns and geometric (CAGR) expected return: rejected as the headline
  "retorno esperado" per clarification (arithmetic chosen); CAGR may be added as
  a secondary labelled metric in a later iteration if desired.
- 60/40-style monthly resampling: rejected; daily gives more samples and is
  simpler to reason about for tests.

---

## 3. Risk profiling rules (deterministic layer)

### Decision

- **Four discrete profiles**: `conservador`, `moderado`, `dinámico`, `agresivo`.
- **Scoring questionnaire**: each answer maps to an integer score; total score is
  bucketed into the four profiles via **documented, half-open thresholds**
  (e.g. `[0, t1)`, `[t1, t2)`, `[t2, t3)`, `[t3, max]`) so boundary values are
  deterministic (resolves FR-004 edge case).
- Thresholds, weights, and the boundary rule live in `config.yaml` + `data/`,
  not hard-coded, so they are auditable and testable.

### Rationale

Half-open intervals give an unambiguous, testable boundary policy. Externalising
the table keeps Principle V (traceability) intact: every profile decision maps to
the input score and the published threshold.

### Alternatives considered

- ML/heuristic classifier: rejected — non-deterministic, opaque, violates
  Principles I and V.

---

## 4. Rebalancing rule (deterministic layer)

### Decision

- **Absolute deviation in percentage points** per asset class, default **5 p.p.**,
  configurable (per clarification + FR-018/FR-019).
- Trigger: rebalance if `max(|peso_actual − peso_objetivo|) ≥ umbral`.
- **Suggested moves**: for each class, `delta = peso_objetivo − peso_actual`;
  report reductions (negative) and increases (positive) that net to zero. Input
  is **weights in %** that must sum to 100 (FR-019a); reject otherwise.
- Output is informational only — no order execution (FR-021 / Principle II).

### Rationale

Simple, predictable, trivially testable at/below/above threshold (SC-008).

### Alternatives considered

- Relative-deviation and Swedroe 5/25 band rules: offered in clarification,
  user chose absolute p.p.; rejected for v1 simplicity.

---

## 5. Local LLM explanation layer (Ollama)

### Decision

- **Ollama** on `localhost` behind an `ExplanationService` with a single method
  `explain(profile, portfolio, metrics) -> str`.
- Default model configured in `config.yaml` (e.g. `llama3.1:8b` or
  `qwen2.5:7b` — Spanish-capable, locally runnable); the exact model is a config
  value, not a code dependency.
- **Prompt contract**: the prompt provides only already-computed facts and
  instructs the model to *redactar* (write up) in Spanish, plain language; it
  **never** asks the model to decide, choose, or compute anything (FR-015/FR-016,
  Principle I).
- **Graceful degradation**: on unavailability/timeout the service returns a
  typed "explanation unavailable" result; the API/UI still show portfolio +
  metrics (FR-017).
- **Testability**: the Ollama client is injected and **mocked in tests** so the
  suite never requires a running model.

### Rationale

Keeps the non-deterministic component fully isolated and optional, satisfying the
separation-of-concerns and explainability principles.

### Alternatives considered

- llama.cpp / direct GGUF binding: more setup friction than Ollama's HTTP API.
- Hosted LLM API: violates Principle III (local-only) for the explanation path.

---

## 6. Caching, persistence, and configuration

### Decision

- **SQLite** (single local file, e.g. `data/cache/roboadvisor.db`, git-ignored)
  for: price cache, user profiles, generated portfolios.
- **Price cache TTL = 24h**, regenerated on demand; **never committed** (add to
  `.gitignore`). On a cache hit within TTL, no network call is made; the data's
  as-of date is surfaced (FR-012).
- **`config.yaml`**: thresholds, annualisation factor, history window (10y), LLM
  model + timeout, cache TTL, data paths.
- Schema versioning via a tiny `schema_version` table / lightweight migration on
  startup.

### Rationale

SQLite is zero-config, local, and satisfies Principle III. TTL caching minimises
network dependence (Principle III) and keeps things deterministic when offline.

### Alternatives considered

- Parquet/CSV cache: weaker for concurrent reads and structured queries than
  SQLite; rejected.
- Postgres: unnecessary for single-user local scope.

---

## 7. Backend / frontend architecture

### Decision

- **FastAPI** backend exposing: profiling, portfolio generation, metrics,
  explanation, rebalancing. Auto OpenAPI docs. **No auth in v1** (single-user,
  binds to `127.0.0.1`).
- **Streamlit** frontend consuming the REST API, for rapid prototyping; the
  clean REST contract enables a later SPA migration (v2).
- The **"no es asesoramiento financiero" disclaimer** is a first-class, non
  -dismissible element on every screen/response surface that shows
  recommendations/metrics/rebalancing (FR-022 / Principle II) — implemented both
  as a constant returned by the API and as a persistent UI banner.

### Rationale

Matches the user's stack and the constitution; binding to localhost reinforces
Principle III. Separating API from UI keeps the decision/explanation layers
reusable.

### Alternatives considered

- Streamlit-only (no API): faster but couples logic to UI and blocks the v2 SPA
  path; rejected.

---

## 8. Testing strategy

### Decision

- **pytest**; quant layer (`profiling`, `portfolio/metrics`, `rebalancing`) has
  **mandatory edge-case coverage** (Principle IV): profile boundaries,
  contradictory questionnaires, empty/short price series, missing prices,
  weights not summing to 100, threshold at/below/above.
- **Synthetic fixtures** for deterministic price matrices (no network in unit
  tests).
- **Minimal FastAPI integration tests** via `TestClient` for each endpoint.
- **Mocked Ollama client** so the explanation path is tested without a model;
  include an explicit "LLM unavailable → graceful degradation" test.
- Coverage gate on the decision layer (target: 100% of decision modules).

### Rationale

Directly encodes Constitution Principle IV and the spec's deterministic
guarantees (SC-001…SC-004, SC-008).

---

## Resolved unknowns summary

| Topic | Resolution |
|-------|------------|
| UCITS coverage in yfinance | Covered via exchange-suffixed tickers; pin one listing/currency per ETF; document gaps |
| Fallback provider | Stooq (`pandas-datareader`) + manual CSV import, behind `PriceProvider` |
| Expected-return definition | Arithmetic mean of daily returns × 252 |
| History window | 10 years; report "insufficient history" otherwise |
| Profile count & boundaries | 4 profiles; half-open threshold intervals |
| Rebalance rule | Absolute deviation in p.p., default 5, weights-in-% input |
| LLM runtime | Ollama on localhost, isolated service, mocked in tests, graceful degradation |
| Storage | Local SQLite; price cache TTL 24h, git-ignored |

**All NEEDS CLARIFICATION resolved. Ready for Phase 1.**

## Sources

- [yfinance Ticker reference](https://ranaroussi.github.io/yfinance/reference/yfinance.ticker_tickers.html)
- [yfinance issue #2340 — historical data access / premium gating](https://github.com/ranaroussi/yfinance/issues/2340)
- [yfinance issue #1610 — historic data correctness](https://github.com/ranaroussi/yfinance/issues/1610)
- [yfinance issue #359 — "no data found, symbol may be delisted"](https://github.com/ranaroussi/yfinance/issues/359)
- [Reliably download historical market data with Python (Ran Aroussi)](https://aroussi.com/post/python-yahoo-finance)
- [UCITS ETF guide for European investors (2026)](https://www.eupersonalfinance.eu/articles/ucits-etf)
