---

description: "Task list for RoboAdvisor Educativo de Carteras de ETFs"
---

# Tasks: RoboAdvisor Educativo de Carteras de ETFs

**Input**: Design documents from `/specs/001-roboadvisor-etf-educativo/`

**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅

**Tests**: **MANDATORY** for this feature. The project Constitution (Principle IV)
requires unit tests with edge cases for all financial decision logic (perfilado,
asignación, métricas, umbrales de rebalanceo) and a coverage gate on the decision
layer. This **overrides** the template's default "tests optional" note.

**Organization**: Tasks are grouped by user story (priority order from spec.md)
to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story the task belongs to (US1–US5)
- Exact file paths are included in each task

## Path Conventions

Web app local con dominio compartido: `src/` (módulos de dominio + `api/` + `ui/`)
y `tests/` en la raíz del repositorio, según `plan.md`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Inicialización del proyecto y estructura base

- [X] T001 Create project structure per plan.md (`src/{profiling,portfolio,market,explanation,api,ui,persistence}/`, `tests/{unit,integration,explanation}/`, `data/`) with `__init__.py` files
- [X] T002 Initialize uv project in `pyproject.toml` with Python 3.11+ and dependencies (fastapi, uvicorn, streamlit, pandas, numpy, yfinance, pandas-datareader, httpx, pyyaml, pydantic, pytest, pytest-cov, pytest-mock, respx)
- [X] T003 [P] Configure linting/formatting (ruff + black) and pytest/coverage settings in `pyproject.toml`
- [X] T004 [P] Create `config.example.yaml` and `config.yaml` (umbral_rebalanceo_pp=5, window_years=10, annualization_factor=252, cache_ttl_hours=24, llm_model, llm_timeout_s, data paths) and loader `src/config.py`
- [X] T005 [P] Add `.gitignore` entries for `data/cache/*.db` and caché artifacts (never commit price cache)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infraestructura común que DEBE existir antes de cualquier user story

**⚠️ CRITICAL**: Ninguna user story puede empezar hasta completar esta fase

- [X] T006 Implement SQLite local persistence in `src/persistence/db.py` (connection to local db file, table creation for `user_profiles`, `generated_portfolios`, `price_cache`, `schema_version`, startup migration)
- [X] T007 [P] Create shared domain types/enums in `src/common/domain.py` (`RiskProfile` enum, `DecisionTrace`, dataclasses for `ModelPortfolio`, `PriceSeries`, `PortfolioMetrics`)
- [X] T008 [P] Define the fixed disclaimer constant ("herramienta educativa, no asesoramiento") in `src/common/disclaimer.py` (used by every API response and UI surface — FR-022)
- [X] T009 [P] Create seed data files `data/etf_universe.yaml` (per ETF: isin, yahoo_tickers ordered, stooq_symbol, asset_class, currency) and `data/model_portfolios.yaml` (4 perfiles, allocations sum 100%)
- [X] T010 [P] Implement seed loaders + validation in `src/common/seed.py` (load universe & model portfolios; assert each portfolio sums to 100% — FR-006)
- [X] T011 [P] Unit test seed integrity in `tests/unit/test_seed.py` (every model portfolio sums to 100%, every asset class resolves to an ETF with a single pinned listing/currency — SC-002)

**Checkpoint**: Foundation lista — las user stories pueden comenzar

---

## Phase 3: User Story 1 - Cuestionario → cartera (Priority: P1) 🎯 MVP

**Goal**: El usuario responde el cuestionario, obtiene un perfil de riesgo discreto
determinista y su cartera modelo asociada.

**Independent Test**: Responder el cuestionario con varias combinaciones y verificar
perfil y cartera correctos y deterministas, sin red ni LLM (SC-001, SC-002).

### Tests for User Story 1 (MANDATORY — write first, ensure they FAIL)

- [X] T012 [P] [US1] Unit tests for profile scoring edge cases in `tests/unit/profiling/test_scoring.py` (boundary scores resolve to upper bucket `[a,b)`, contradictory answers, all 4 dimensions, deterministic repeatability — FR-002/FR-004, SC-001)
- [X] T013 [P] [US1] Unit tests for incomplete questionnaire in `tests/unit/profiling/test_questionnaire.py` (missing required answers → no profile — FR-003)
- [X] T014 [P] [US1] Unit tests for model portfolio selection in `tests/unit/portfolio/test_models.py` (each profile maps to a portfolio summing 100% — FR-005/FR-006)
- [X] T015 [P] [US1] Contract/integration tests for `/questionnaire`, `/profile`, `/portfolio` in `tests/integration/api/test_us1_endpoints.py` (200 shapes, disclaimer present, 422 on incomplete — FR-022)

### Implementation for User Story 1

- [X] T016 [P] [US1] Implement questionnaire definition + loader in `src/profiling/questionnaire.py` (4 dimensions, options with scores, required flags)
- [X] T017 [US1] Implement scoring in `src/profiling/scoring.py` (`compute_score`, `score_to_profile` with half-open thresholds from config; raise `IncompleteQuestionnaire`)
- [X] T018 [US1] Implement model portfolio resolution in `src/portfolio/models.py` (profile → `ModelPortfolio` from seed)
- [X] T019 [US1] Create `DecisionTrace` creation + persistence in `src/persistence/db.py` usage (store response, profile, score, portfolio — Principle V, SC-009)
- [X] T020 [P] [US1] Define pydantic schemas in `src/api/schemas.py` (Questionnaire, QuestionnaireResponse, ProfileResult, Portfolio per contracts/openapi.yaml)
- [X] T021 [US1] Implement `/questionnaire`, `/profile`, `/portfolio` routes in `src/api/routes.py` + wire app in `src/api/main.py` (bind 127.0.0.1, OpenAPI, disclaimer in every response)
- [X] T022 [US1] Add validation + error handling (incomplete questionnaire → 422 with `Error` schema)
- [X] T023 [P] [US1] Minimal Streamlit screens in `src/ui/app.py` (questionnaire form → profile + portfolio view, persistent disclaimer banner — FR-022)

**Checkpoint**: US1 funcional e independientemente testeable (MVP)

---

## Phase 4: User Story 5 - Privacidad local de los datos (Priority: P1)

**Goal**: Garantizar que respuestas, perfil y cartera permanecen en la máquina local;
única salida externa = precios en solo lectura.

**Independent Test**: Ejecutar el flujo monitorizando la red y verificar 0 transmisiones
de datos de perfil; backend solo en loopback (SC-005, SC-006).

### Tests for User Story 5 (MANDATORY)

- [X] T024 [P] [US5] Privacy/network test in `tests/integration/test_privacy.py` (assert app binds 127.0.0.1; with prices mocked, no outbound calls carry profile data; profiles persisted only in local SQLite — FR-023/FR-024, SC-005)

### Implementation for User Story 5

- [X] T025 [US5] Enforce loopback binding + no-telemetry config in `src/api/main.py` and `src/config.py` (host fixed to 127.0.0.1; document that only the price provider may reach the network)
- [X] T026 [US5] Confirm all user data writes go through `src/persistence/db.py` to the local db only; add a guard/comment preventing profile data in any outbound payload (FR-023)
- [X] T027 [P] [US5] Document privacy guarantees + cache git-ignore in `quickstart.md`/`README` section and verify `data/cache` is ignored (Principle III)

**Checkpoint**: US1 + US5 verificables de forma independiente

---

## Phase 5: User Story 2 - Métricas con datos reales (Priority: P2)

**Goal**: Calcular retorno esperado anualizado, volatilidad anualizada, máximo drawdown
y correlaciones sobre 10 años, con precios reales (solo lectura) y caché local.

**Independent Test**: Con una cartera y precios fijos (caché), las 4 métricas se calculan
de forma determinista, incluyendo casos límite (SC-003).

### Tests for User Story 2 (MANDATORY)

- [X] T028 [P] [US2] Unit tests for metrics in `tests/unit/portfolio/test_metrics.py` (deterministic on fixed synthetic prices; expected return = mean×252, vol = std×√252, drawdown, correlations; short series & missing prices → warning not fabricated value — FR-010/FR-011/FR-013, SC-003)
- [X] T029 [P] [US2] Unit tests for cache TTL in `tests/unit/market/test_cache.py` (hit within 24h, miss/refetch after TTL, serve cached when offline with as_of — FR-009/FR-012)
- [X] T030 [P] [US2] Unit tests for provider fallback + price validation in `tests/unit/market/test_provider.py` (yfinance→stooq→csv cascade mocked; drop non-positive prices; `MarketDataUnavailable` when nothing — research §1)
- [X] T031 [P] [US2] Integration test for `/metrics` in `tests/integration/api/test_us2_endpoints.py` (200 shape with as_of + warnings + disclaimer; 503 when no data)

### Implementation for User Story 2

- [X] T032 [US2] Implement `PriceProvider` interface + yfinance/stooq/csv implementations in `src/market/provider.py` (read-only, exchange-suffixed tickers, fallback cascade — research §1)
- [X] T033 [US2] Implement SQLite price cache with 24h TTL in `src/market/cache.py` (get/put, as_of, source; never committed)
- [X] T034 [US2] Implement price sanitisation + insufficient-history detection in `src/market/provider.py` (positive prices, gap flags, <10y → warning)
- [X] T035 [US2] Implement metrics computation in `src/portfolio/metrics.py` (align dates, daily returns, the 4 metrics, deterministic; populate `warnings`)
- [X] T036 [P] [US2] Add Metrics schema in `src/api/schemas.py` and implement `/metrics` route in `src/api/routes.py` (as_of, warnings, disclaimer)
- [X] T037 [P] [US2] Extend Streamlit UI in `src/ui/app.py` with metrics view (show as_of date and warnings; disclaimer banner)

**Checkpoint**: US1 + US5 + US2 funcionales

---

## Phase 6: User Story 3 - Explicación en lenguaje natural (Priority: P2)

**Goal**: Un LLM local (Ollama) genera una explicación en español a partir de (perfil,
cartera, métricas), sin decidir nada y con degradación limpia si falla.

**Independent Test**: Dada una traza, la explicación está en español, describe solo datos
presentes, y cartera/métricas no cambian; con LLM caído, el flujo sigue (SC-004, FR-017).

### Tests for User Story 3 (MANDATORY — Ollama mocked)

- [X] T038 [P] [US3] Unit tests for explanation service in `tests/explanation/test_service.py` (mocked Ollama: OK path; UNAVAILABLE and TIMEOUT return typed result without raising; portfolio/metrics unchanged before/after — FR-015/FR-017, SC-004)
- [X] T039 [P] [US3] Integration test for `/explanation` in `tests/integration/api/test_us3_endpoints.py` (200 with status OK/UNAVAILABLE + disclaimer; never blocks portfolio/metrics)

### Implementation for User Story 3

- [X] T040 [P] [US3] Implement injectable Ollama client in `src/explanation/client.py` (httpx to localhost; timeout from config; raises typed errors)
- [X] T041 [P] [US3] Implement prompt templates in `src/explanation/prompts.py` (Spanish, plain language; only "redactar" from provided facts; never asks the model to decide — FR-016)
- [X] T042 [US3] Implement `ExplanationService.explain` in `src/explanation/service.py` (consumes trace; returns `Explanation` with status; graceful degradation; no mutation of inputs)
- [X] T043 [US3] Add Explanation schema in `src/api/schemas.py` and implement `/explanation` route in `src/api/routes.py` (link explanation_id to trace)
- [X] T044 [P] [US3] Extend Streamlit UI in `src/ui/app.py` to show the explanation (or "explicación no disponible" message when status≠OK)

**Checkpoint**: US1 + US5 + US2 + US3 funcionales

---

## Phase 7: User Story 4 - Cuándo y cómo rebalancear (Priority: P3)

**Goal**: Detectar deriva por desviación absoluta en p.p. (default 5) y sugerir
movimientos para volver al objetivo; solo informativo, nunca ejecuta órdenes.

**Independent Test**: Con cartera objetivo y composición actual (pesos %), decidir
correctamente at/below/above threshold y calcular movimientos (SC-008).

### Tests for User Story 4 (MANDATORY)

- [X] T045 [P] [US4] Unit tests for rebalancing in `tests/unit/portfolio/test_rebalancing.py` (deviation below/at/above threshold; weights not summing 100 → reject; moves net to zero — FR-018/FR-019/FR-019a, SC-008)
- [X] T046 [P] [US4] Integration test for `/rebalance` in `tests/integration/api/test_us4_endpoints.py` (200 analysis with disclaimer; 422 when current ≠ 100%)
- [X] T047 [P] [US4] Unit test for `explain_rebalance` in `tests/explanation/test_rebalance_explanation.py` (mocked Ollama: redacts the provided `moves` in Spanish; UNAVAILABLE/TIMEOUT degrade cleanly; **does not alter the calculated moves** — FR-020a)

### Implementation for User Story 4

- [X] T048 [US4] Implement rebalancing logic in `src/portfolio/rebalancing.py` (`analyze(target, current, threshold_pp)`; validate sum==100; `needs_rebalance`; `moves`) — deterministic, no LLM (FR-020)
- [X] T049 [US4] Implement `explain_rebalance(profile, current_portfolio, target_portfolio, moves)` in `src/explanation/service.py` + prompt template in `src/explanation/prompts.py` (LLM **only redacts** the already-calculated moves; never decides/recalculates — FR-020a, Principle I)
- [X] T050 [P] [US4] Add RebalanceRequest/RebalanceAnalysis schemas (incl. optional `explanation` field) in `src/api/schemas.py` and implement `/rebalance` route in `src/api/routes.py` (always returns calculated `moves`; includes redacted text when LLM available, degrades otherwise — FR-020/FR-020a/FR-017)
- [X] T051 [P] [US4] Extend Streamlit UI in `src/ui/app.py` with current-weights input (% summing 100), threshold control, and rebalance result (moves always shown; redacted explanation when available; informational, disclaimer)

**Checkpoint**: Todas las user stories funcionales

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Mejoras transversales y verificación final

- [X] T052 [P] Verify coverage gate on the decision layer (`src/profiling`, `src/portfolio`) is 100% via `pytest --cov`; fail build below threshold (Principle IV)
- [X] T053 [P] Add `README.md` with disclaimer, privacy guarantees, and uv run instructions
- [X] T054 [P] Confirm disclaimer appears on every API response and every Streamlit screen (FR-022) — add a regression test in `tests/integration/test_disclaimer.py`
- [X] T055 Run `quickstart.md` end-to-end validation (questionnaire → portfolio → metrics → explanation → rebalance), including the offline-with-cache path
- [X] T056 [P] Code cleanup, type hints, and docstrings across `src/`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sin dependencias — empezar de inmediato
- **Foundational (Phase 2)**: depende de Setup — BLOQUEA todas las user stories
- **User Stories (Phase 3–7)**: dependen de Foundational
  - Orden de prioridad: P1 (US1, US5) → P2 (US2, US3) → P3 (US4)
  - Con equipo, pueden paralelizarse tras Foundational
- **Polish (Phase 8)**: depende de las stories deseadas completas

### User Story Dependencies

- **US1 (P1)**: tras Foundational. Base para el resto (define perfil + cartera + traza)
- **US5 (P1)**: tras Foundational. Transversal de privacidad; verifica el binding y la persistencia local (independiente de US2–US4)
- **US2 (P2)**: tras Foundational; usa la cartera de US1 como input (independientemente testeable con carteras fijas)
- **US3 (P2)**: tras US1 (necesita perfil+cartera); idealmente tras US2 para explicar métricas, pero degrada si faltan
- **US4 (P3)**: tras US1 (necesita cartera objetivo). `explain_rebalance` reutiliza el cliente Ollama de US3 (T040); si US3 no está hecho o el LLM no está disponible, US4 degrada y sigue siendo testeable de forma independiente (los movimientos deterministas siempre se muestran)

### Within Each User Story

- Tests escritos y en rojo ANTES de implementar (Principle IV)
- Models/seed antes de services; services antes de endpoints; endpoints antes de UI

### Parallel Opportunities

- Setup: T003, T004, T005 en paralelo
- Foundational: T007–T011 en paralelo (distintos ficheros)
- Dentro de cada story, los tests marcados [P] corren en paralelo, igual que schemas/UI en ficheros distintos
- Tras Foundational, distintos desarrolladores pueden tomar US1/US5, luego US2/US3/US4

---

## Parallel Example: User Story 1

```bash
# Tests de US1 juntos (deben fallar primero):
Task: "Unit tests for profile scoring edge cases in tests/unit/profiling/test_scoring.py"
Task: "Unit tests for incomplete questionnaire in tests/unit/profiling/test_questionnaire.py"
Task: "Unit tests for model portfolio selection in tests/unit/portfolio/test_models.py"
Task: "Contract/integration tests for endpoints in tests/integration/api/test_us1_endpoints.py"

# Implementación paralelizable de US1:
Task: "Implement questionnaire definition in src/profiling/questionnaire.py"
Task: "Define pydantic schemas in src/api/schemas.py"
Task: "Minimal Streamlit screens in src/ui/app.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 + privacidad US5)

1. Phase 1: Setup
2. Phase 2: Foundational (CRÍTICO — bloquea todo)
3. Phase 3: US1 (cuestionario → cartera) → **STOP & VALIDATE**
4. Phase 4: US5 (verificación de privacidad) — refuerza la garantía del MVP
5. Demo del MVP (vía `/docs` o Streamlit)

### Incremental Delivery

1. Setup + Foundational → base lista
2. US1 + US5 → MVP privado y determinista
3. US2 → métricas reales → demo
4. US3 → explicación LLM (con degradación) → demo
5. US4 → rebalanceo → demo
6. Polish → coverage gate, disclaimer regression, quickstart e2e

---

## Notes

- **Tests obligatorios** por Constitución (Principio IV): la capa de decisión exige
  cobertura de casos límite; el cliente Ollama se mockea siempre.
- [P] = ficheros distintos, sin dependencias.
- [Story] mapea cada tarea a su user story para trazabilidad (Principio V).
- Commit tras cada tarea o grupo lógico; la caché de precios nunca se commitea.
- El disclaimer "no es asesoramiento" es requisito de primera clase en toda salida.
