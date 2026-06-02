# Data Model: RoboAdvisor Educativo de Carteras de ETFs

**Feature**: `001-roboadvisor-etf-educativo` | **Date**: 2026-06-02

Deriva de las entidades del spec y de las decisiones de `research.md`. Distingue
entre **seed data** (commiteado en `data/`), **estado persistido local** (SQLite)
y **objetos de dominio en memoria** (capa de decisión).

---

## Entidades de dominio (capa determinista)

### RiskProfile (enum)

Perfil de riesgo discreto. Valores: `CONSERVADOR`, `MODERADO`, `DINAMICO`,
`AGRESIVO`.

### QuestionnaireQuestion (seed)

- `id: str` — identificador estable de la pregunta.
- `dimension: enum` — `HORIZONTE | TOLERANCIA_PERDIDAS | OBJETIVO | EXPERIENCIA`.
- `text: str`
- `options: list[AnswerOption]` — cada opción con `label: str` y `score: int`.
- `required: bool` (siempre `true` en v1).

**Reglas**: las 4 dimensiones MUST estar presentes (FR-001); todas las preguntas
requeridas (FR-003).

### QuestionnaireResponse (estado de usuario)

- `response_id: str`
- `answers: dict[question_id, option_id]`
- `created_at: datetime`

**Validación**: completa solo si responde todas las preguntas requeridas; si no,
no se calcula perfil (FR-003).

### ProfileScoringRule (seed / config)

- `thresholds: list[int]` — fronteras semiabiertas `[t1, t2, t3]` que parten el
  score total en 4 buckets (FR-002/FR-004).
- `boundary_policy: "lower-inclusive"` — intervalos `[a, b)`; el valor frontera
  cae en el bucket superior. Documentado y testeable.

**Regla**: `score = Σ option.score`; bucket por intervalo semiabierto → perfil.
Determinista y reproducible (SC-001).

### AssetClass (seed)

- `id: str` — p. ej. `RV_GLOBAL`, `RV_EMERGENTES`, `RENTA_FIJA`, `MAT_PRIMAS`.
- `name: str`
- `etf: ETFRef` — ETF que representa la clase.

### ETFRef (seed)

- `isin: str` — identificador canónico del fondo.
- `name: str`
- `yahoo_tickers: list[str]` — listings candidatos en orden de preferencia
  (p. ej. `["VWCE.DE", "VWRA.L"]`); se fija una divisa por listing.
- `stooq_symbol: str | None` — símbolo para el fallback.
- `currency: str` — divisa del listing elegido (coherencia de métricas).

**Regla**: un mismo ISIN MUST resolverse a un único listing/divisa por cálculo
para no mezclar series (research.md §1).

### ModelPortfolio (seed)

- `profile: RiskProfile`
- `allocations: dict[asset_class_id, weight_pct]`

**Validación**: `Σ weight_pct == 100` (FR-006, SC-002). Una cartera por perfil.

### PriceSeries (dominio, derivado de mercado)

- `ticker: str`
- `currency: str`
- `points: list[(date, adj_close: float)]`
- `as_of: datetime` — fecha de los datos usados (FR-012).
- `source: enum` — `YFINANCE | STOOQ | CSV | CACHE`.

**Validación**: precios `> 0`; huecos y outliers marcados/saneados; si no cubre
la ventana de 10 años → marca `insufficient_history` (FR-010/FR-013).

### PortfolioMetrics (dominio, derivado)

- `expected_return_annual: float` — media diaria × 252 (research.md §2).
- `volatility_annual: float` — std diaria × √252.
- `max_drawdown: float` — máxima caída pico-valle del acumulado.
- `correlations: matrix[asset_class_id × asset_class_id]`.
- `window_years: int = 10`
- `as_of: datetime`
- `warnings: list[str]` — p. ej. histórico insuficiente para un ETF.

**Regla**: determinista para una matriz de precios fija (SC-003).

### RebalanceAnalysis (dominio, derivado)

- `target: dict[asset_class_id, weight_pct]`
- `current: dict[asset_class_id, weight_pct]` — input del usuario, **suma 100%**.
- `threshold_pp: float` — desviación absoluta en p.p. (default 5).
- `needs_rebalance: bool` — `max(|current − target|) ≥ threshold_pp`.
- `moves: dict[asset_class_id, delta_pp]` — `target − current`; netean a 0.

**Validación**: rechaza `current` que no sume 100% (FR-019a); informativo, sin
órdenes (FR-021).

### DecisionTrace (dominio — Principio V)

Encadena la trazabilidad completa:

- `trace_id: str`
- `response_id: str` → `profile: RiskProfile` (+ `score`, `rule_version`)
- → `portfolio: ModelPortfolio`
- → `metrics: PortfolioMetrics`
- → `explanation_id: str | None`

**Regla**: cada recomendación MUST reconstruirse desde su traza (FR-025, SC-009).

### Explanation (derivado — capa LLM)

- `explanation_id: str`
- `trace_id: str`
- `text_es: str` — texto en español, sin jerga.
- `model: str` — modelo Ollama usado.
- `status: enum` — `OK | UNAVAILABLE | TIMEOUT`.

**Regla**: se genera **solo** a partir de la traza; no altera cartera ni métricas
(FR-015/FR-016, SC-004). En `UNAVAILABLE/TIMEOUT`, cartera y métricas se muestran
igual (FR-017).

### Disclaimer (constante transversal)

- `text_es: str` — aviso fijo de "herramienta educativa, no asesoramiento".

**Regla**: presente en toda respuesta/superficie con recomendaciones (FR-022).

---

## Estado persistido (SQLite local)

| Tabla | Propósito | Campos clave |
|-------|-----------|--------------|
| `user_profiles` | Respuestas + perfil calculado | `response_id`, `answers_json`, `profile`, `score`, `created_at` |
| `generated_portfolios` | Carteras generadas + traza | `trace_id`, `response_id`, `profile`, `portfolio_json`, `metrics_json`, `created_at` |
| `price_cache` | Caché de precios (TTL 24h) | `ticker`, `series_json`, `as_of`, `fetched_at`, `source` |
| `schema_version` | Versionado de esquema | `version` |

**Privacidad (Principio III)**: todas las tablas son locales; el fichero
`data/cache/roboadvisor.db` está git-ignored y nunca se commitea.

**Caché (FR-009)**: hit si `now − fetched_at < 24h`; si no, refetch (o fallback /
servir caché vieja offline indicando `as_of`).

---

## Relaciones

```text
QuestionnaireResponse 1──1 RiskProfile ──1 ModelPortfolio ──* AssetClass ──1 ETFRef
                                          │
                                          └──1 PortfolioMetrics ──* PriceSeries
DecisionTrace 1──1 (Response, Profile, Portfolio, Metrics) ──0..1 Explanation
RebalanceAnalysis: (ModelPortfolio.target, current[usuario], threshold)
```

## Reglas de validación consolidadas (testeables)

1. Cuestionario incompleto → sin perfil (FR-003).
2. Score frontera → bucket superior (`[a,b)`) determinista (FR-004, SC-001).
3. `Σ ModelPortfolio.allocations == 100` (FR-006, SC-002).
4. Métricas deterministas para precios fijos (FR-011, SC-003).
5. Precios `> 0`; histórico < 10y → warning, no valor inventado (FR-010/FR-013).
6. `current` de rebalanceo suma 100% o se rechaza (FR-019a).
7. `needs_rebalance` ⇔ `max(|current−target|) ≥ threshold_pp` (SC-008).
8. Cartera/métricas idénticas antes y después de explicación (SC-004).
9. Toda recomendación reconstruible vía `DecisionTrace` (SC-009).
