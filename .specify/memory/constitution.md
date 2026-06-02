<!--
SYNC IMPACT REPORT
==================
Version change: TEMPLATE (unversioned) → 1.0.0
Rationale: Initial ratification of the project constitution. First concrete
fill of the template, establishing five binding principles and full
governance. A 1.0.0 baseline (not a PATCH/MINOR) is correct because no prior
versioned constitution existed.

Principles defined (template slot → final name):
- [PRINCIPLE_1_NAME] → I. Separación de Responsabilidades (Decisión Determinista vs. Explicación)
- [PRINCIPLE_2_NAME] → II. No es Asesoramiento Financiero
- [PRINCIPLE_3_NAME] → III. Privacidad Local por Defecto
- [PRINCIPLE_4_NAME] → IV. Calidad y Testing de la Lógica Financiera
- [PRINCIPLE_5_NAME] → V. Explicabilidad y Trazabilidad

Sections defined (template slot → final name):
- [SECTION_2_NAME] → Restricciones Adicionales (Arquitectura y Datos)
- [SECTION_3_NAME] → Flujo de Trabajo y Puertas de Calidad

Templates reviewed for consistency:
- ✅ .specify/templates/plan-template.md — Constitution Check gate is generic;
     references this file by version. No edits required.
- ✅ .specify/templates/spec-template.md — Scope/requirements structure is
     compatible with the principles. No edits required.
- ✅ .specify/templates/tasks-template.md — Task categories already include
     testing/quality phases compatible with Principle IV. No edits required.
- ✅ .specify/templates/checklist-template.md — Generic; no principle-specific
     references that conflict. No edits required.

Follow-up TODOs: none. RATIFICATION_DATE set to initial adoption date
(2026-06-02) since this is the first ratification.
-->

# RoboAdvisor Educativo de Carteras de ETFs — Constitución

## Principios Fundamentales

### I. Separación de Responsabilidades (Decisión Determinista vs. Explicación)

La lógica de asignación y rebalanceo de cartera MUST ser 100% determinista,
reproducible y testeable: dada la misma entrada (perfil, precios, parámetros),
MUST producir siempre exactamente la misma salida.

- El motor de decisión (perfilado de riesgo, asignación, umbrales de
  rebalanceo, cálculo de métricas) MUST estar implementado como código
  determinista, sin dependencia de fuentes de aleatoriedad no sembradas ni de
  modelos generativos.
- El LLM local MUST limitarse a generar explicaciones en lenguaje natural a
  partir de decisiones **ya tomadas**. El LLM MUST NOT decidir, alterar,
  reordenar ni recalcular ninguna parte de la cartera o sus métricas.
- La interfaz entre el motor de decisión y la capa de explicación MUST ser
  unidireccional: las decisiones fluyen hacia el LLM; nada producido por el LLM
  retroalimenta el estado de la cartera.

**Razón**: La corrección financiera y la auditabilidad exigen que las
decisiones sean verificables y repetibles. Un LLM es no determinista por
naturaleza y no puede ser la fuente de verdad de una recomendación de cartera.

### II. No es Asesoramiento Financiero

La aplicación es una herramienta educativa y de simulación, no un servicio de
asesoramiento de inversión regulado.

- Toda recomendación, informe o vista que presente una asignación o rebalanceo
  MUST mostrar de forma visible y no descartable un aviso de que no constituye
  asesoramiento de inversión regulado.
- La aplicación MUST NOT ejecutar órdenes reales contra ningún bróker ni
  integrar rutas de ejecución de operaciones reales.
- El lenguaje de las explicaciones MUST evitar formulaciones que impliquen una
  garantía de resultados o una recomendación personalizada vinculante.

**Razón**: Operar como herramienta educativa sin disclaimers visibles o con
ejecución real expondría a los usuarios a riesgos regulatorios y financieros
que el proyecto no asume.

### III. Privacidad Local por Defecto

Los datos del perfil del usuario MUST permanecer en la máquina local y MUST NOT
transmitirse a ningún servicio externo.

- La única conexión externa permitida es la descarga de precios de mercado, que
  MUST realizarse en modo solo lectura.
- Los precios descargados MUST almacenarse en una caché local para minimizar la
  dependencia de la red; la aplicación MUST poder operar con datos en caché
  cuando la red no esté disponible.
- Ninguna telemetría, perfil, cartera ni resultado de simulación MUST salir de
  la máquina local sin una acción explícita e informada del usuario.

**Razón**: Los datos financieros personales son sensibles; el procesamiento
local elimina la superficie de exposición y la dependencia de terceros.

### IV. Calidad y Testing de la Lógica Financiera

Toda regla financiera MUST estar cubierta por tests unitarios, incluyendo casos
límite.

- MUST existir tests unitarios para: perfilado de riesgo, asignación de cartera,
  umbrales de rebalanceo y cálculo de métricas.
- Los casos límite (carteras vacías, pesos en los límites, datos de precio
  faltantes o atípicos, fronteras entre perfiles de riesgo) MUST estar
  cubiertos explícitamente.
- La cobertura de la capa de lógica de decisión es obligatoria; un cambio en
  una regla financiera MUST NOT integrarse sin su test correspondiente.
- Los tests de la lógica de decisión MUST ser deterministas y no depender de la
  red ni del LLM.

**Razón**: Un error silencioso en una regla financiera produce
recomendaciones incorrectas indistinguibles a simple vista; los tests son la
única garantía sostenible de corrección.

### V. Explicabilidad y Trazabilidad

Cada recomendación MUST ser trazable hasta los datos de entrada y las reglas
que la generaron. No se permiten cajas negras en la capa de decisión.

- Cada decisión (asignación, rebalanceo, clasificación de riesgo) MUST poder
  reconstruirse a partir de: la entrada usada, los parámetros aplicados y la
  regla concreta que la produjo.
- La capa de decisión MUST exponer la traza necesaria para que la capa de
  explicación describa el "porqué" sin inventar justificaciones.
- Las explicaciones generadas por el LLM MUST basarse exclusivamente en la traza
  de decisión proporcionada y MUST NOT introducir factores no presentes en ella.

**Razón**: La explicabilidad es la base tanto del valor educativo del producto
como de la confianza del usuario; una recomendación que no puede explicarse no
puede mostrarse.

## Restricciones Adicionales (Arquitectura y Datos)

- El sistema MUST estar estructurado en al menos dos capas separadas: (1) un
  **motor de decisión** determinista y (2) una **capa de explicación** basada en
  LLM local. La frontera entre ambas MUST ser explícita en el código.
- El LLM MUST ejecutarse localmente; el proyecto MUST NOT depender de un servicio
  de inferencia remoto para la generación de explicaciones.
- El acceso a datos de mercado MUST aislarse tras una capa de obtención de
  precios con caché, de modo que el resto del sistema consuma precios sin
  conocer su origen (red o caché).
- Los avisos de "no es asesoramiento financiero" MUST tratarse como un requisito
  de producto de primera clase, presente en toda salida orientada al usuario que
  contenga recomendaciones.

## Flujo de Trabajo y Puertas de Calidad

- Toda especificación (`spec`) y plan (`plan`) MUST verificar el cumplimiento de
  estos principios antes de pasar a implementación (Constitution Check).
- Ningún cambio en la lógica de decisión MUST integrarse sin: (a) tests
  unitarios con casos límite y (b) una traza de explicabilidad verificable.
- Toda nueva ruta de salida orientada al usuario MUST confirmar la presencia del
  aviso de no asesoramiento.
- Cualquier introducción de una conexión externa nueva MUST justificarse contra
  el Principio III y, salvo la descarga de precios en solo lectura, MUST
  rechazarse por defecto.

## Gobernanza

Esta Constitución MUST tener precedencia sobre cualquier otra práctica,
convención o preferencia técnica del proyecto. En caso de conflicto entre una
decisión técnica y un principio, el principio prevalece.

**Cómo guían las decisiones técnicas**: Cada decisión de diseño, cada `spec`,
`plan` y `tasks`, MUST evaluarse explícitamente contra los cinco principios. La
fase de "Constitution Check" en la planificación es obligatoria y bloqueante.

**Qué hacer ante una propuesta en conflicto**: Si una propuesta entra en
conflicto con un principio, MUST seguirse este orden:
1. Rediseñar la propuesta para cumplir el principio.
2. Si no es posible, documentar la justificación del conflicto y proponer una
   enmienda a la Constitución (ver versionado). La propuesta MUST NOT
   implementarse mientras contradiga un principio vigente.
3. Las excepciones temporales MUST registrarse de forma explícita, con
   alcance y fecha de revisión; no existen excepciones implícitas.

**Cómo se versiona esta Constitución**: Las enmiendas requieren documentación
del cambio, su justificación y, si aplica, un plan de migración para los
artefactos dependientes. El versionado sigue versionado semántico:
- **MAJOR**: eliminaciones o redefiniciones incompatibles de principios o
  gobernanza.
- **MINOR**: adición de un principio/sección nuevo o ampliación material de la
  guía existente.
- **PATCH**: aclaraciones, correcciones de redacción y refinamientos no
  semánticos.

Toda enmienda MUST actualizar la versión, la fecha de última modificación y el
Sync Impact Report, y MUST revisar la consistencia de las plantillas
dependientes (`plan`, `spec`, `tasks`, `checklist`).

**Version**: 1.0.0 | **Ratified**: 2026-06-02 | **Last Amended**: 2026-06-02
