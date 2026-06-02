# Feature Specification: RoboAdvisor Educativo de Carteras de ETFs

**Feature Branch**: `001-roboadvisor-etf-educativo`

**Created**: 2026-06-02

**Status**: Draft

**Input**: User description: "Construye un roboadvisor educativo que recomienda carteras de ETFs indexados según el perfil de riesgo del usuario. Cuestionario de perfilado → perfil discreto → cartera modelo → métricas con datos reales (solo lectura) → explicación en español generada por LLM local → detección de desviación y sugerencia de rebalanceo. Sin brókers, sin ejecución de órdenes, datos del perfil siempre locales."

## Clarifications

### Session 2026-06-02

- Q: ¿Cómo debe definirse el umbral de rebalanceo (FR-018/FR-019)? → A: Desviación
  **absoluta en puntos porcentuales** por clase de activo (por defecto 5 p.p., configurable).
- Q: ¿Cómo debe calcularse el "retorno esperado" de la cartera (FR-010)? → A: **Media de los
  retornos periódicos históricos, anualizada (aritmética)**, para emparejar con la volatilidad
  anualizada.
- Q: ¿Qué ventana histórica usar para calcular las métricas? → A: **10 años**; si un ETF carece de
  histórico suficiente, se informa la limitación (no se inventan valores).
- Q: ¿Cómo introduce el usuario la composición actual de su cartera para el rebalanceo (US4)? → A:
  **Pesos en porcentaje** por clase de activo, que deben sumar 100%.

### Session 2026-06-02 (resolución F1 de /speckit-analyze)

- Q: FR-020 promete explicación en lenguaje natural de los movimientos de rebalanceo, pero el
  contrato de la capa de explicación no recibía rebalanceo. ¿Cómo se resuelve? → A: **Opción A** —
  la capa determinista calcula los movimientos y la capa de explicación se **extiende con un método
  `explain_rebalance(profile, current_portfolio, target_portfolio, moves)`** que **solo redacta** el
  texto a partir de esos movimientos ya calculados (el LLM nunca decide ni recalcula).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Obtener una cartera a partir del cuestionario de perfil (Priority: P1)

El usuario completa un cuestionario de perfilado que cubre horizonte temporal, tolerancia a
pérdidas, objetivo de inversión y experiencia previa. El sistema calcula un perfil de riesgo
discreto y le presenta la cartera modelo de ETFs correspondiente (asignación porcentual por clase
de activo).

**Why this priority**: Es el núcleo del producto y el MVP mínimo viable. Sin perfilado y cartera
no hay nada que explicar, medir ni rebalancear. Entrega valor por sí solo: el usuario obtiene una
cartera adecuada a su perfil.

**Independent Test**: Se puede probar de forma aislada respondiendo el cuestionario con distintas
combinaciones de respuestas y verificando que el perfil calculado y la cartera modelo asignada son
correctos y deterministas, sin necesidad de datos de mercado ni del LLM.

**Acceptance Scenarios**:

1. **Given** un usuario que no ha respondido el cuestionario, **When** completa todas las
   preguntas obligatorias, **Then** el sistema calcula exactamente un perfil de riesgo discreto y
   muestra la cartera modelo asociada con la asignación porcentual por clase de activo.
2. **Given** el mismo conjunto de respuestas, **When** el usuario repite el cuestionario, **Then**
   el sistema produce siempre el mismo perfil y la misma cartera (resultado determinista y
   reproducible).
3. **Given** un cuestionario incompleto, **When** el usuario intenta obtener la cartera, **Then**
   el sistema indica qué respuestas faltan y no calcula un perfil parcial.
4. **Given** cualquier pantalla que muestre una cartera, **When** el usuario la visualiza,
   **Then** se muestra de forma visible el aviso de que es una herramienta educativa y no
   asesoramiento financiero.

---

### User Story 2 - Ver métricas de riesgo/retorno calculadas con datos reales (Priority: P2)

El usuario consulta las métricas de su cartera calculadas con precios históricos reales descargados
en modo solo lectura: retorno esperado, volatilidad anualizada, máximo drawdown histórico y
correlaciones entre los activos.

**Why this priority**: Aporta el rigor cuantitativo que distingue al producto de una simple tabla
de asignaciones, pero depende de que exista una cartera (US1).

**Independent Test**: Con una cartera dada y un conjunto fijo de precios históricos (datos en
caché), verificar que las cuatro métricas se calculan correctamente y de forma determinista,
incluyendo casos límite (series cortas, precios faltantes).

**Acceptance Scenarios**:

1. **Given** una cartera modelo asignada, **When** el sistema dispone de precios históricos (de red
   o de caché local), **Then** calcula y muestra retorno esperado, volatilidad anualizada, máximo
   drawdown histórico y la matriz de correlaciones entre activos.
2. **Given** que la red no está disponible pero existen precios en caché, **When** el usuario
   solicita las métricas, **Then** el sistema las calcula a partir de la caché e indica la fecha de
   los datos utilizados.
3. **Given** que no hay datos de mercado (ni red ni caché) para un activo, **When** el usuario
   solicita las métricas, **Then** el sistema informa de la limitación de forma clara y no inventa
   valores.
4. **Given** un conjunto fijo de precios históricos, **When** se recalculan las métricas, **Then**
   los resultados son idénticos entre ejecuciones (deterministas).

---

### User Story 3 - Recibir una explicación en lenguaje natural (Priority: P2)

El usuario recibe una explicación en español, clara y sin jerga, generada por un modelo de lenguaje
local, de por qué esa asignación encaja con su perfil y qué significa cada métrica. El LLM no
modifica la cartera; solo la traduce a lenguaje natural.

**Why this priority**: Es la propuesta de valor educativa diferencial, pero solo tiene sentido una
vez que existen la cartera (US1) y, preferiblemente, las métricas (US2).

**Independent Test**: Dada una decisión de cartera y su traza (perfil, asignación, métricas), pedir
la explicación y verificar que (a) está en español sin jerga, (b) describe la asignación y las
métricas realmente presentes en la traza, y (c) la cartera y las métricas resultantes son idénticas
antes y después de generar la explicación.

**Acceptance Scenarios**:

1. **Given** una cartera y sus métricas ya calculadas, **When** el usuario solicita la explicación,
   **Then** el sistema genera un texto en español que justifica la asignación frente al perfil y
   explica el significado de cada métrica.
2. **Given** una explicación generada, **When** se compara la cartera y las métricas antes y después
   de generarla, **Then** son exactamente iguales (el LLM no altera la cartera).
3. **Given** que el LLM local no está disponible, **When** el usuario solicita la explicación,
   **Then** el sistema muestra la cartera y las métricas con un mensaje de que la explicación en
   lenguaje natural no está disponible, sin bloquear el resto de la funcionalidad.
4. **Given** la traza de decisión, **When** se genera la explicación, **Then** el texto no introduce
   factores, activos ni cifras que no estén presentes en la traza.

---

### User Story 4 - Saber cuándo y cómo rebalancear (Priority: P3)

El usuario introduce (o el sistema toma) la composición actual de su cartera y el sistema detecta si
se ha desviado de la asignación objetivo más allá de un umbral configurable. Si es así, sugiere los
movimientos necesarios para volver al objetivo y los explica. Nunca ejecuta órdenes: solo informa.

**Why this priority**: Es funcionalidad de seguimiento, valiosa pero no necesaria para el primer
valor entregado; depende de que exista una cartera objetivo (US1).

**Independent Test**: Con una cartera objetivo y una composición actual dadas, verificar de forma
determinista que el sistema decide correctamente si hay que rebalancear según el umbral y, en su
caso, calcula los movimientos correctos por clase de activo.

**Acceptance Scenarios**:

1. **Given** una cartera objetivo y una composición actual (pesos en %) cuya desviación máxima por
   clase de activo es inferior al umbral en puntos porcentuales, **When** el usuario solicita el
   análisis de rebalanceo, **Then** el sistema indica que no es necesario rebalancear.
2. **Given** una desviación que supera el umbral en al menos una clase de activo, **When** el usuario
   solicita el análisis, **Then** la capa determinista calcula los movimientos (qué reducir y qué
   aumentar, en puntos porcentuales) para volver a la asignación objetivo y, si el LLM local está
   disponible, `explain_rebalance` redacta esos movimientos en lenguaje natural; si no, se muestran
   los movimientos calculados sin el texto redactado.
3. **Given** un umbral de rebalanceo configurado por el usuario, **When** se cambia su valor,
   **Then** la decisión de rebalanceo se recalcula de forma consistente con el nuevo umbral.
4. **Given** cualquier sugerencia de rebalanceo, **When** el usuario la visualiza, **Then** queda
   visible que se trata de información educativa y que el sistema no ejecuta ninguna orden.

---

### User Story 5 - Privacidad local de los datos personales (Priority: P1)

El usuario tiene la garantía de que sus respuestas al cuestionario, su perfil y la composición de su
cartera permanecen en su máquina local y no se transmiten a ningún servicio externo.

**Why this priority**: Es una restricción no negociable derivada de la constitución y un criterio de
aceptación transversal; su incumplimiento invalida el producto.

**Independent Test**: Ejecutar el flujo completo monitorizando las conexiones de red y verificar que
la única conexión externa es la descarga de precios de mercado en solo lectura, y que ningún dato de
perfil sale de la máquina.

**Acceptance Scenarios**:

1. **Given** un usuario que completa el cuestionario, **When** se observa el tráfico de red durante
   todo el flujo, **Then** ningún dato del perfil, respuestas o cartera abandona la máquina local.
2. **Given** el funcionamiento normal, **When** el sistema necesita datos de mercado, **Then** la
   única conexión externa permitida es la descarga de precios en modo solo lectura, con caché local.
3. **Given** que la persistencia de datos del usuario es local, **When** el usuario revisa dónde se
   guardan sus datos, **Then** puede comprobar que residen únicamente en su máquina.

---

### Edge Cases

- **Respuestas en frontera entre perfiles**: cuando la puntuación del cuestionario cae justo en el
  límite entre dos perfiles, la regla de asignación debe ser determinista y documentada (a qué
  perfil se asigna el valor frontera).
- **Cuestionario contradictorio**: respuestas internamente inconsistentes (p. ej. horizonte muy
  corto pero alta tolerancia a pérdidas) deben producir igualmente un perfil definido según reglas
  explícitas.
- **Precios faltantes o atípicos**: huecos en las series, días sin cotización o valores claramente
  erróneos no deben corromper las métricas; el sistema debe tratarlos con una regla explícita.
- **Series históricas demasiado cortas**: si un ETF no tiene suficiente histórico para una métrica,
  el sistema debe informarlo en lugar de devolver un valor engañoso.
- **Caché obsoleta**: cuando los precios en caché superan cierta antigüedad y no hay red, el sistema
  debe seguir funcionando indicando claramente la fecha de los datos.
- **Cartera vacía o pesos que no suman 100%**: el sistema debe detectar y rechazar composiciones
  inválidas en el análisis de rebalanceo.
- **LLM local ausente o lento**: la indisponibilidad de la capa de explicación no debe impedir
  obtener la cartera ni las métricas.
- **Suma de asignación objetivo**: toda cartera modelo debe sumar 100% por construcción; cualquier
  desviación es un error de configuración a detectar.

## Requirements *(mandatory)*

### Functional Requirements

**Perfilado de riesgo**

- **FR-001**: El sistema MUST presentar un cuestionario de perfilado que cubra, como mínimo,
  horizonte temporal, tolerancia a pérdidas, objetivo de inversión y experiencia previa.
- **FR-002**: El sistema MUST calcular un perfil de riesgo discreto a partir de las respuestas
  mediante reglas deterministas y reproducibles (misma entrada → mismo perfil).
- **FR-003**: El sistema MUST exigir que todas las preguntas obligatorias estén respondidas antes de
  calcular un perfil, sin generar perfiles parciales.
- **FR-004**: Las reglas de asignación de perfil MUST resolver de forma explícita y documentada los
  casos frontera entre perfiles.

**Carteras modelo**

- **FR-005**: El sistema MUST asociar a cada perfil de riesgo una cartera modelo con una asignación
  porcentual entre clases de activo representadas por ETFs (p. ej. renta variable global, mercados
  emergentes, renta fija, materias primas).
- **FR-006**: Toda cartera modelo MUST tener una asignación que sume 100%.
- **FR-007**: El sistema MUST mostrar al usuario la cartera modelo recomendada con su desglose por
  clase de activo y los ETFs que la representan.

**Datos de mercado y métricas**

- **FR-008**: El sistema MUST descargar precios históricos de mercado exclusivamente en modo solo
  lectura.
- **FR-009**: El sistema MUST almacenar en caché local los precios descargados y poder operar con la
  caché cuando la red no esté disponible.
- **FR-010**: El sistema MUST calcular, por cartera, las siguientes métricas con datos reales sobre
  una ventana histórica de 10 años: **retorno esperado** (media de los retornos periódicos
  históricos, anualizada), **volatilidad anualizada**, **máximo drawdown histórico** y
  **correlaciones entre activos**. Si un ETF no dispone de 10 años de histórico, el sistema MUST
  informar la limitación en lugar de devolver un valor engañoso.
- **FR-011**: El cálculo de métricas MUST ser determinista para un conjunto fijo de precios de
  entrada.
- **FR-012**: El sistema MUST indicar la fecha/antigüedad de los datos de mercado utilizados en el
  cálculo de métricas.
- **FR-013**: El sistema MUST informar de forma clara cuando falten datos para un activo o métrica,
  sin inventar valores.

**Explicación por LLM local**

- **FR-014**: El sistema MUST generar, mediante un modelo de lenguaje local, una explicación en
  español, clara y sin jerga, de por qué la asignación encaja con el perfil y qué significa cada
  métrica.
- **FR-015**: El LLM MUST NOT decidir, modificar, reordenar ni recalcular la cartera o sus métricas;
  solo traduce a lenguaje natural decisiones ya tomadas.
- **FR-016**: La explicación MUST basarse exclusivamente en la traza de decisión (perfil, asignación,
  métricas) y MUST NOT introducir factores, activos o cifras ausentes en ella.
- **FR-017**: Si el LLM local no está disponible, el sistema MUST seguir mostrando la cartera y las
  métricas, indicando que la explicación no está disponible.

**Rebalanceo**

- **FR-018**: El sistema MUST permitir configurar un umbral de desviación para el rebalanceo,
  expresado como **desviación absoluta en puntos porcentuales** por clase de activo, con un valor
  por defecto de 5 puntos porcentuales.
- **FR-019**: El sistema MUST detectar, de forma determinista, cuándo el peso actual de al menos una
  clase de activo se desvía de su peso objetivo en un número de puntos porcentuales mayor o igual al
  umbral configurado.
- **FR-019a**: El usuario MUST introducir la composición actual de su cartera como **pesos en
  porcentaje** por clase de activo, que deben sumar 100%; el sistema MUST rechazar composiciones que
  no sumen 100%.
- **FR-020**: Cuando se supera el umbral, la **capa determinista** MUST calcular los movimientos
  necesarios (qué reducir y qué aumentar, en puntos porcentuales) para volver a la asignación
  objetivo.
- **FR-020a**: La **capa de explicación** MUST exponer un método
  `explain_rebalance(profile, current_portfolio, target_portfolio, moves)` que genera, mediante el
  LLM local, un texto en español que **solo redacta** los movimientos ya calculados por la capa
  determinista. El LLM MUST NOT decidir, recalcular ni alterar los movimientos (coherente con
  FR-015/FR-016). Si el LLM no está disponible, el sistema MUST mostrar igualmente los movimientos
  calculados sin el texto redactado (coherente con FR-017).
- **FR-021**: El sistema MUST NOT ejecutar órdenes ni conectarse a ningún bróker; el rebalanceo es
  únicamente informativo.

**Restricciones transversales (constitución)**

- **FR-022**: El sistema MUST mostrar de forma visible, en toda la interfaz que presente
  recomendaciones, carteras, métricas o rebalanceos, el aviso de que es una herramienta educativa y
  de simulación y no constituye asesoramiento financiero regulado.
- **FR-023**: Los datos del perfil del usuario (respuestas, perfil, cartera) MUST permanecer en la
  máquina local y MUST NOT transmitirse a ningún servicio externo bajo ninguna circunstancia.
- **FR-024**: La única conexión externa permitida MUST ser la descarga de precios de mercado en modo
  solo lectura.
- **FR-025**: Cada recomendación MUST ser trazable hasta los datos de entrada y las reglas que la
  generaron (perfil → cartera → métricas → explicación), sin cajas negras en la capa de decisión.

### Key Entities *(include if feature involves data)*

- **Cuestionario de perfil**: conjunto de preguntas obligatorias (horizonte temporal, tolerancia a
  pérdidas, objetivo de inversión, experiencia previa) y las respuestas del usuario.
- **Perfil de riesgo**: categoría discreta (p. ej. conservador, moderado, dinámico, agresivo)
  derivada de las respuestas del cuestionario mediante reglas deterministas.
- **Clase de activo**: categoría de inversión (renta variable global, mercados emergentes, renta
  fija, materias primas, etc.) representada por uno o más ETFs.
- **ETF**: instrumento indexado que representa una clase de activo; identificado por su símbolo y
  asociado a una serie de precios históricos.
- **Cartera modelo**: asignación porcentual entre clases de activo (suma 100%) asociada a un perfil
  de riesgo.
- **Serie de precios**: histórico de precios de un ETF descargado en solo lectura y cacheado
  localmente, con fecha de los datos.
- **Métricas de cartera**: retorno esperado, volatilidad anualizada, máximo drawdown histórico y
  matriz de correlaciones, calculadas a partir de las series de precios.
- **Traza de decisión**: registro encadenado que vincula respuestas → perfil → cartera → métricas →
  explicación, garantizando la explicabilidad.
- **Configuración de rebalanceo**: umbral de desviación configurable por el usuario.
- **Composición actual de cartera**: pesos actuales por clase de activo usados para el análisis de
  rebalanceo.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100% de los cuestionarios completos producen exactamente un perfil de riesgo
  discreto, y repetir las mismas respuestas produce el mismo perfil el 100% de las veces.
- **SC-002**: Para todo perfil, el sistema muestra una cartera modelo cuya asignación suma 100% en
  el 100% de los casos.
- **SC-003**: Las cuatro métricas (retorno esperado, volatilidad anualizada, máximo drawdown,
  correlaciones) se calculan de forma idéntica entre ejecuciones para un mismo conjunto de precios
  el 100% de las veces.
- **SC-004**: La cartera y las métricas son idénticas antes y después de generar la explicación en
  lenguaje natural en el 100% de los casos (el LLM no altera la cartera).
- **SC-005**: Durante el flujo completo, ningún dato del perfil del usuario sale de la máquina local
  (0 transmisiones externas de datos de perfil verificables mediante monitorización de red).
- **SC-006**: La única conexión externa observada es la descarga de precios en solo lectura, y el
  sistema funciona con caché cuando la red no está disponible en el 100% de los casos con caché
  válida.
- **SC-007**: El aviso de "no es asesoramiento financiero" es visible en el 100% de las pantallas que
  muestran recomendaciones, carteras, métricas o rebalanceos.
- **SC-008**: El sistema detecta correctamente la necesidad de rebalanceo según el umbral en el 100%
  de los casos de prueba con casos límite definidos (justo por debajo, en y por encima del umbral).
- **SC-009**: Cada recomendación mostrada puede reconstruirse hasta sus datos de entrada y reglas en
  el 100% de los casos (trazabilidad completa).
- **SC-010**: Un usuario sin conocimientos financieros previos completa el cuestionario y obtiene su
  cartera recomendada en menos de 5 minutos.

## Assumptions

- **Perfiles de riesgo**: se asumen cuatro perfiles discretos (conservador, moderado, dinámico,
  agresivo) según el ejemplo del enunciado; el número y nombres exactos podrán refinarse en
  planificación sin alterar el flujo.
- **Aplicación local y monousuario**: la aplicación se ejecuta en la máquina del usuario; multiusuario
  y autenticación quedan explícitamente fuera de alcance en esta versión.
- **Umbral de rebalanceo**: desviación absoluta en puntos porcentuales por clase de activo, con valor
  por defecto de 5 p.p., configurable por el usuario (clarificado en sesión 2026-06-02).
- **Ventana histórica de métricas**: 10 años; si un ETF carece de histórico suficiente se informa la
  limitación (clarificado en sesión 2026-06-02).
- **Definición de retorno esperado**: media de los retornos periódicos históricos anualizada
  (aritmética), para emparejar con la volatilidad anualizada (clarificado en sesión 2026-06-02).
- **Fuente de precios**: se asume una fuente pública de precios históricos de ETFs accesible en solo
  lectura; la elección concreta es una decisión de implementación posterior.
- **Composición actual para rebalanceo**: el usuario proporciona la composición actual como pesos en
  porcentaje por clase de activo (suman 100%); no se integra con cuentas reales ni brókers
  (clarificado en sesión 2026-06-02).
- **Idioma**: la interfaz y las explicaciones se presentan en español.
- **Backtesting interactivo** y **optimización personalizada de cartera** más allá de las carteras
  modelo por perfil quedan fuera de alcance en esta primera versión.
- **Conectividad**: el usuario puede no tener red en algunos momentos; el sistema debe degradar
  correctamente apoyándose en la caché local.
