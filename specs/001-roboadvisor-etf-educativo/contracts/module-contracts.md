# Internal Module Contracts (capa de dominio)

**Feature**: `001-roboadvisor-etf-educativo`

Contratos de las interfaces internas que aíslan la **capa de decisión
determinista** de la **capa de explicación** y de las fuentes externas. Son la
frontera que refuerza los Principios I, III y V de la Constitución.

## `market.PriceProvider` (interfaz)

```python
class PriceProvider(Protocol):
    def get_prices(self, ticker: str, start: date, end: date) -> PriceSeries: ...
```

- Solo lectura. Implementaciones: `YFinanceProvider`, `StooqProvider`,
  `CsvProvider`. Selección/fallback en cascada (research.md §1).
- Lanza `MarketDataUnavailable` si ninguna fuente ni la caché tienen datos.
- El resto del dominio depende de esta interfaz, no de yfinance (Principio I).

## `market.PriceCache`

```python
def get(ticker: str) -> PriceSeries | None   # None si miss o TTL expirado (24h)
def put(series: PriceSeries) -> None          # persiste en SQLite local
```

- TTL 24h; nunca commitea (Principio III).

## `profiling`

```python
def compute_score(answers: dict[str, str], questionnaire: Questionnaire) -> int
def score_to_profile(score: int, rule: ProfileScoringRule) -> RiskProfile
```

- Determinista; `score_to_profile` usa intervalos semiabiertos `[a, b)`.
- `compute_score` exige respuestas completas (lanza `IncompleteQuestionnaire`).

## `portfolio.metrics`

```python
def compute_metrics(portfolio: ModelPortfolio,
                    prices: dict[str, PriceSeries],
                    window_years: int = 10) -> PortfolioMetrics
```

- Puro y determinista para una matriz de precios fija (SC-003). Sin red, sin LLM.

## `portfolio.rebalancing`

```python
def analyze(target: dict[str, float],
            current: dict[str, float],
            threshold_pp: float = 5.0) -> RebalanceAnalysis
```

- Valida `sum(current) == 100`; `needs_rebalance = max(|current-target|) >= threshold_pp`.

## `explanation.ExplanationService`

```python
def explain(profile: RiskProfile,
            portfolio: ModelPortfolio,
            metrics: PortfolioMetrics) -> Explanation

def explain_rebalance(profile: RiskProfile,
                      current_portfolio: ModelPortfolio,
                      target_portfolio: ModelPortfolio,
                      moves: list[RebalanceMove]) -> Explanation
```

- Recibe **solo decisiones ya tomadas**; nunca decide (Principios I, V).
- Cliente Ollama inyectable y **mockeable**; en fallo devuelve
  `Explanation(status=UNAVAILABLE|TIMEOUT)` sin propagar excepción (FR-017).
- No muta `portfolio` ni `metrics` (SC-004).
- `explain_rebalance` (FR-020a): la capa determinista calcula los `moves`; el
  LLM **solo los redacta** en lenguaje natural y nunca los recalcula ni los
  altera. Degrada igual que `explain` si el modelo no está disponible.
