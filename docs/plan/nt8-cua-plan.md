# Plan tecnico y de producto: CUA para NinjaTrader NT8

## Objetivo
Construir una herramienta local para operar NinjaTrader NT8 mediante CUA (Computer User Assistant Agent) con foco inicial en:

1. Reconocer y validar un workspace complejo de NT8.
2. Identificar 4 charts y sus temporalidades y elementos visuales relevantes.
3. Tomar capturas consistentes de los graficos.
4. Nombrar y almacenar las imagenes con una convencion estable por activo y fecha.
5. Ejecutar navegacion temporal y pasos repetibles de backtesting.
6. Aprender reglas y habilidades incrementales con feedback humano.

## Principios de diseno
- Priorizar un flujo local, reproducible y auditable.
- Separar percepcion, decision y ejecucion.
- Hacer habilidades pequenas, versionadas y verificables.
- Mantener el conocimiento operativo en formato legible por humanos y procesable por maquina.
- Evitar automatizaciones fragiles basadas en una sola captura o una sola secuencia.
- Disenar para correccion humana rapida: cada paso importante debe poder revisarse y corregirse.

## Supuestos del workspace de NT8
- La aplicacion de NinjaTrader ya esta abierta en el workspace correcto.
- El layout contiene un Market Analyzer a la izquierda y 4 charts visibles en una grilla fija.
- Los charts muestran VWAP, desviaciones estandar y el area previa del periodo anterior.
- El agente puede enfocar la ventana, leer la pantalla y ejecutar interacciones basicas de UI.
- La primera fase no busca automatizar todo el backtesting, solo estabilizar percepcion y captura.

## Arquitectura propuesta

```mermaid
flowchart LR
  A["CUA Orchestrator"] --> B["Perception Layer"]
  A --> C["Skill Runner"]
  A --> D["Capture Pipeline"]
  A --> E["Knowledge Store"]
  B --> F["Workspace Map"]
  B --> G["Chart Detector"]
  C --> H["Atomic Skills"]
  D --> I["Named Images"]
  E --> J["Markdown Rules"]
  E --> K["SQLite Metadata"]
  H --> L["Human Feedback"]
  L --> J
  L --> K
```

### 1) CUA Orchestrator
Responsable de coordinar el ciclo:
- detectar contexto,
- escoger skill,
- ejecutar accion,
- verificar resultado,
- registrar evidencia,
- pedir feedback si hay ambiguedad.

### 2) Perception Layer
Modulo para leer la interfaz de NT8 y producir una representacion estructurada del estado actual:
- ventana activa,
- disposicion del workspace,
- cantidad de charts visibles,
- etiquetas visuales,
- temporales percibidas,
- señales de error o desalineacion.

### 3) Skill Runner
Sistema de habilidades pequenas y aprendibles. Cada skill debe tener:
- nombre,
- proposito,
- precondiciones,
- pasos,
- senales de exito,
- senales de fallo,
- ejemplos,
- version.

Skills iniciales sugeridas:
- `focus_nt8_window`
- `detect_workspace_layout`
- `identify_chart_panels`
- `verify_timeframes`
- `capture_chart_snapshot`
- `name_and_store_image`
- `scroll_back_one_interval`
- `keep_two_development_areas_visible`
- `validate_vwap_and_standard_deviation_layers`

### 4) Capture Pipeline
Pipeline para producir imagenes consistentes:
- activar el workspace objetivo,
- validar que los 4 charts estan visibles,
- capturar solo la region relevante,
- guardar con nombre estable,
- registrar metadata de captura,
- asociar la captura con el estado visual detectado.

Convencion inicial de nombre:
- `<ACTIVO>_<YYYY-MM-DD>_<TIMEFRAME-MAIN>_<RUN-ID>.png`

Ejemplo:
- `ES_2026-04-03_weekly_0001.png`

### 5) Knowledge Store
Arquitectura mixta recomendada:

#### Markdown
Usarlo para:
- instrucciones operativas,
- definicion de skills,
- reglas de lectura visual,
- checklist de validacion,
- notas de entrenamiento,
- decisiones de arquitectura.

#### SQLite
Usarlo para:
- ejecuciones,
- eventos de interaccion,
- etiquetas humanas,
- estados detectados,
- versiones de skills,
- metricas de calidad,
- historial de capturas.

Motivo: el sistema es local, necesita trazabilidad y aprendizaje incremental, y SQLite reduce complejidad frente a una base remota.

## Estructura de carpetas recomendada

```text
docs/
  plan/
    nt8-cua-plan.md
    skills/
      README.md
      workspace-detection.md
      chart-recognition.md
      capture-policy.md
      navigation-policy.md
    rules/
      chart-reading-rules.md
      annotation-guidelines.md
    feedback/
      human-review-template.md
data/
  captures/
  labels/
  runs/
  nt8-cua.sqlite
```

## Datos a almacenar

### En Markdown
- definicion de cada skill,
- reglas visuales por timeframe,
- convenciones de nombres,
- checklist de revision,
- incidencias conocidas,
- ejemplos correctos e incorrectos.

### En SQLite
- `runs`: cada sesion o intento,
- `steps`: pasos ejecutados por run,
- `captures`: ruta, activo, fecha, timeframe, resultado,
- `observations`: senales visuales detectadas,
- `labels`: correcciones humanas,
- `skills`: nombre, version, estado,
- `skill_outcomes`: exito o fallo por contexto,
- `issues`: errores recurrentes.

## Estrategia de entrenamiento y feedback humano
1. Empezar con clasificacion manual del layout correcto.
2. Registrar capturas y la respuesta esperada del operador.
3. Comparar percepcion del agente contra la etiqueta humana.
4. Guardar discrepancias como ejemplos de entrenamiento.
5. Revisar primero los fallos de contexto, luego los fallos de accion.
6. Convertir cada correccion repetida en una regla o skill reutilizable.
7. Promover solo habilidades validadas a produccion interna.

### Tipos de feedback utiles
- texto corto,
- correccion estructurada,
- audio transcrito a texto,
- combinacion de imagen y texto,
- eventualmente video para casos complejos.

## Fases del proyecto

### Fase 0: Descubrimiento y anclaje
Objetivo: asegurar que el agente entiende el workspace.
- identificar la ventana correcta,
- detectar los 4 charts,
- confirmar temporalidades,
- validar que VWAP y desviaciones estan visibles.

Entrega:
- checklist de lectura visual,
- primer mapa del workspace,
- evidencia de deteccion correcta.

### Fase 1: Captura minima viable
Objetivo: tomar capturas de los charts y guardar archivos con nombres consistentes.
- capturar solo la region relevante,
- nombrar por activo y fecha,
- almacenar en carpeta local del proyecto,
- registrar metadata en SQLite.

Entrega:
- pipeline de captura reproducible,
- estructura de carpetas estable,
- naming convention validada.

### Fase 2: Navegacion temporal
Objetivo: mover el grafico hacia atras y mantener visibilidad de areas de desarrollo.
- desplazamiento controlado,
- validar que se ve al menos una semana previa en el chart semanal,
- asegurar dos areas de valor en desarrollo visibles cuando aplique.

Entrega:
- skill de navegacion temporal,
- reglas de verificacion visual,
- logs de correccion.

### Fase 3: Backtesting asistido
Objetivo: ejecutar una secuencia repetible de backtesting.
- abrir instrumento,
- moverse por fechas especificas,
- capturar estado antes y despues,
- anotar operacion o senal relevante.

Entrega:
- secuencia operativa,
- reglas de validacion,
- control de errores y reintentos.

### Fase 4: Aprendizaje y escalado
Objetivo: convertir el sistema en una libreria de skills.
- versionar skills,
- medir precision,
- priorizar casos de uso de mayor valor,
- generalizar a mas layouts o activos.

Entrega:
- catalogo de skills,
- metricas de precision,
- backlog priorizado.

## Criterios de exito iniciales
- El agente identifica correctamente el workspace objetivo sin intervencion manual en la mayoria de las sesiones.
- El sistema reconoce los 4 charts y sus roles visuales principales.
- Las capturas se guardan con nombre consistente y en carpeta correcta.
- La navegacion temporal alcanza el estado esperado sin perder el contexto visual.
- Las correcciones humanas se convierten en reglas reutilizables.
- Existe trazabilidad completa de cada run.

## Riesgos y mitigaciones

### Riesgo: layout cambiante
Mitigacion:
- usar anclajes visuales multiples,
- validar relaciones espaciales y no solo posiciones absolutas,
- mantener un fallback de correccion humana.

### Riesgo: percepcion visual inestable
Mitigacion:
- dividir la lectura en subskills,
- registrar evidencia de cada observacion,
- comparar con ejemplos etiquetados.

### Riesgo: automatizacion fragil
Mitigacion:
- disenar pasos cortos,
- reintentar acciones con verificacion,
- no encadenar acciones criticas sin confirmacion.

### Riesgo: exceso de complejidad temprana
Mitigacion:
- empezar solo con deteccion y captura,
- posponer la automatizacion total,
- convertir cada aprendizaje en una skill pequena.

### Riesgo: perdida de contexto operativo
Mitigacion:
- usar Markdown como fuente de verdad humana,
- usar SQLite para eventos y metricas,
- exigir versionado de reglas y skills.

## Buenas practicas externas incorporadas

### 1) Inspeccion antes de automatizacion
- Antes de automatizar NT8 hay que inspeccionar el arbol de controles y no depender solo de coordenadas o vision.
- Si `Inspect.exe` o Accessibility Insights muestran mejor la jerarquia que herramientas Win32 clasicas, la base debe ser `UI Automation`.
- Solo cuando un control o canvas no exponga bien accesibilidad conviene caer a mouse, teclado y validacion visual.

Implicacion para este proyecto:
- El Market Analyzer, menus, ventanas y botones deben resolverse primero por `UIA`.
- Los charts, overlays VWAP, desviaciones y rectangulos de area previa probablemente requeriran capa visual adicional.

### 2) Separar control estructurado de percepcion visual
- La mejor estabilidad en Windows suele venir de una arquitectura hibrida: selectores/control tree para navegar y vision para interpretar charts y overlays.
- Este proyecto no debe empezar como "screen bot" puro.

Implicacion para este proyecto:
- Skill de foco, seleccion de instrumento, menu y workspace: preferencia UIA.
- Skill de lectura de temporalidades, VWAP, areas de valor y evidencia: preferencia captura + interpretacion multimodal.

### 3) Verificacion despues de cada accion
- Las acciones criticas deben ser cortas, verificables y con evidencia antes de continuar.
- Un scroll, drag o cambio de fecha no debe encadenarse a la siguiente accion sin comprobar que el chart quedo en el estado esperado.

Implicacion para este proyecto:
- Cada skill debe terminar con una verificacion visible o estructurada.
- Toda accion relevante debe dejar screenshot, metadata y resultado.

### 4) Feedback humano como parte del sistema
- En interfaces complejas, las primeras versiones deben registrar discrepancias entre lo que cree el agente y lo que confirma el operador.
- Las correcciones repetidas deben convertirse en reglas versionadas o ejemplos reutilizables.

Implicacion para este proyecto:
- El aprendizaje inicial debe ser supervisado.
- Las narrativas de chart y las correcciones del operador deben persistirse en Markdown y SQLite.

### 5) Audio solo si aporta trazabilidad
- Si se agrega voz, la arquitectura recomendada para flujos operativos suele ser audio a texto, decision estructurada y, opcionalmente, respuesta hablada.
- Esto facilita auditoria, correccion y versionado mejor que una interaccion solo por audio.

Implicacion para este proyecto:
- Para entrenamiento y feedback, conviene priorizar texto estructurado o audio transcrito.
- El video debe reservarse para casos de layout ambiguo o movimientos complejos del chart.

## Decision arquitectonica recomendada
Para esta etapa, la mejor base es una arquitectura hibrida:
- Markdown para conocimiento, reglas y skills.
- SQLite para estado, historial, etiquetas y metricas.
- Skills atomizadas y versionadas.
- Un orquestador central que solo coordine, no concentre toda la logica.

Si el proyecto crece hacia multiples maquinas o equipos, se puede migrar la capa de datos a una base mas robusta, pero no es necesario para el primer objetivo.

## Proximos pasos inmediatos
1. Crear la estructura `docs/plan/` y el primer set de skills en Markdown.
2. Definir el esquema SQLite minimo.
3. Implementar la fase 0: deteccion del workspace y de los 4 charts.
4. Anadir captura de prueba con naming convention.
5. Incorporar feedback humano para corregir el mapa del workspace.

## Referencias y repositorios de apoyo

### Documentacion y guias
- Accessibility Insights for Windows: https://accessibilityinsights.io/docs/windows/getstarted/setup/
- pywinauto Getting Started: https://airelil-pywinauto.readthedocs.io/en/latest/getting_started.html
- Windows Application Driver: https://microsoft.github.io/WinAppDriver/index.html
- OpenAI Voice Agents guide: https://developers.openai.com/api/docs/guides/voice-agents

### Papers y sistemas relacionados
- UFO: A UI-Focused Agent for Windows OS Interaction: https://arxiv.org/abs/2402.07939

### Repositorios de referencia
- microsoft/UFO: https://github.com/microsoft/UFO
- pywinauto/pywinauto: https://github.com/pywinauto/pywinauto
- microsoft/WinAppDriver: https://github.com/microsoft/WinAppDriver
- microsoft/accessibility-insights-windows: https://github.com/microsoft/accessibility-insights-windows
