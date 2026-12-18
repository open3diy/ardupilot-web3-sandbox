---
name: cryptoeconomic-mining
description: Recorre knowledge-base (foro, wiki, repositorios) y extrae información relevante para los temas de cryptoeconomic-design.md, acumulándola en un fichero por tema. Úsala cuando el usuario pida minar, extraer o recopilar información de la base de conocimiento según el diseño criptoeconómico, o reanudar o consultar esa extracción.
---

# cryptoeconomic-mining

Extrae de knowledge-base hechos sobre la organización que encajan en la lente de `cryptoeconomic-design.md` y los acumula, sin estructurar, en un fichero por tema. No tiene que ser perfecto: es material de referencia para un trabajo posterior.

## Enfoque

- Determinista (scripts): decide qué ficheros se leen, los reparte en lotes por tokens y comprueba que cada fichero de cada lote tiene un veredicto.
- Probabilístico (IA): cada lote lo procesa una sesión nueva de `claude -p`, que lee los ficheros completos y decide qué es relevante. Al ser una sesión por lote, el contexto nunca se acumula.

No se usa búsqueda semántica ni por palabras clave para descartar, porque la relevancia es indirecta: un hilo sobre revisiones atascadas habla de recursos escasos sin nombrarlos.

## Ficheros de la skill

- `topics.md`: los temas de la lente y cómo aparecen en el corpus. Es el contrato de la extracción y se puede mejorar entre ejecuciones.
- `prompts/extract-batch.md`: instrucciones fijas para cada lote.
- `scripts/make_batches.py`: inventario y reparto en lotes.
- `scripts/run_batches.sh`: procesa los lotes pendientes, uno por sesión de `claude -p`.
- `scripts/check_coverage.py`: valida el resultado de un lote.
- `scripts/consolidate.py`: genera los ficheros de temas a partir de los resultados.
- `scripts/status.py`: cuenta los lotes hechos, fallidos y pendientes.

## Entradas y salida

- Lente: `cryptoeconomic-design.md`, en la raíz del workspace.
- Corpus: `knowledge-base/`, entero salvo lo que no es texto y la propia carpeta de salida, que nunca se lee como origen.
- Salida: `knowledge-base/ardupilot-cryptoeconomic-mining`. Contiene un `<tema>.md` por tema, `_candidates.md` con temas propuestos y `_state/` con lotes, resultados y logs.

## Cómo se ejecuta

El usuario no conoce los scripts ni sus parámetros, y no tiene por qué. El agente los maneja por dentro y habla con el usuario en lenguaje normal, sin mencionar comandos ni opciones.

Todos los comandos se ejecutan desde la raíz del repositorio y con el Python del entorno virtual `.venv` de la raíz, nunca con el del sistema. `SKILL` es `.claude/skills/cryptoeconomic-mining` y `OUT` es `knowledge-base/ardupilot-cryptoeconomic-mining`.

### Paso 1: ver en qué punto está

Al lanzar la skill, consulta siempre el estado primero.

```bash
.venv/bin/python $SKILL/scripts/status.py $OUT
```

### Paso 2: preguntar al usuario

Según el estado, haz una sola pregunta y espera la respuesta:

- Si no hay lotes: crea los lotes (comando más abajo) y pregunta "Hay N lotes, unos T tokens. ¿Cuántos proceso?". Si el usuario quiere probar primero con una parte del corpus, crea los lotes solo de esa carpeta.
- Si hay lotes: pregunta "Hay H de N lotes hechos (y F fallidos). ¿Sigo con los pendientes, rehago alguno o empiezo de cero?", y en el primer caso, cuántos.

Crear los lotes (60.000 tokens por lote; `--include` limita a una carpeta, repetible):

```bash
.venv/bin/python $SKILL/scripts/make_batches.py --out $OUT
.venv/bin/python $SKILL/scripts/make_batches.py --out $OUT --include knowledge-base/discuss.ardupilot.org/topics/development-team
```

Empezar de cero borra lotes y resultados, y los ficheros de temas se rehacen en la siguiente consolidación. Antes de hacerlo, confirma con el usuario que quiere perder lo hecho, y después regenera los lotes con `--force`.

### Paso 3: procesar

Procesa los lotes que haya pedido el usuario. Un lote tarda unos minutos; el usuario solo espera.

```bash
# los 5 siguientes pendientes
bash $SKILL/scripts/run_batches.sh $OUT 5
# rehacer los lotes 1 a 5 y el 8
bash $SKILL/scripts/run_batches.sh $OUT 6 1-5,8
```

Si son más de unos pocos lotes, la ejecución no cabe en el chat: dale al usuario el comando para lanzarlo él en una terminal y explícale que se puede parar y reanudar cuando quiera.

### Paso 4: consolidar e informar

Regenera los ficheros de temas y di al usuario cuántos lotes van hechos y qué temas tienen contenido.

```bash
.venv/bin/python $SKILL/scripts/consolidate.py $OUT
```

## Reglas para el agente

- No proceses ningún lote sin que el usuario haya dicho cuántos.
- Si un lote falla, el script se detiene. Avisa al usuario con el contenido de `_state/logs/<lote>.check` y no lo reintentes por tu cuenta.
- No edites a mano los ficheros de temas: se regeneran en cada consolidación.
