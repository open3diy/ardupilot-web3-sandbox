# Diseño de la skill cryptoeconomic-mining

Este documento recoge qué se pidió, qué se construyó y por qué el resultado no sirvió.

## La petición

- Sacar de `knowledge-base` (foro, wiki y repositorios de ArduPilot) la información útil para los temas de `cryptoeconomic-design.md`.
- Guardarla en un fichero por tema. No tiene que ser perfecto: es material de referencia para un trabajo posterior.
- Trabajar por partes, para que la IA no lea con pereza y no se le llene el contexto. Una IA examina cada parte.
- Lanzar la skill desde el chat sin conocer scripts ni parámetros: la skill explica las opciones en lenguaje normal.

## El flujo construido

1. `make_batches.py` recorre `knowledge-base` en orden alfabético. Descarta lo que no es texto (imágenes, binarios, `.param`, `.log`...), los ficheros duplicados y la carpeta de salida. Parte los ficheros de más de 20.000 tokens en trozos de líneas y reparte todo en lotes de 60.000 tokens, contando unos 4 caracteres por token. Cada ejecución crea una carpeta de versión con la fecha.
2. `run_batches.sh` abre una sesión nueva de `claude -p` por cada lote, uno detrás de otro y solo con permiso de lectura. El prompt contiene las instrucciones fijas, la lente, `topics.md` y la lista de ficheros del lote.
3. La IA devuelve una línea JSON por fichero con un veredicto (`relevant` o `none`) y una lista de extracciones. Cada extracción tiene el tema, una cita literal y una nota.
4. `check_coverage.py` comprueba que todos los ficheros del lote tienen veredicto. Si falta alguno, reintenta una vez y después para.
5. `consolidate.py` convierte esas líneas JSON en un fichero Markdown por tema y en un `index.csv` con el veredicto de cada fichero.
6. `status.py` muestra cuántos lotes de cada versión están hechos, fallidos o pendientes.

## El resultado

Un fichero de tema quedaba así:

```markdown
# business-model

Extractos recopilados por la skill cryptoeconomic-mining.

## knowledge-base/discuss.ardupilot.org/topics/development-team/100134-ardupilot-eu-dev-call-2023-03-15.md

Fuente: <https://discuss.ardupilot.org/t/100134>

> Board used by T1-Ranger

Nota: Se acepta y retrocede a 4.4 un cambio para una placa usada por un producto comercial (T1-Ranger).
```

## Qué falló

- Nadie redactaba los hechos. La IA solo devolvía una cita corta y una nota, y un script pegaba esas piezas en el fichero de tema sin entenderlas.
- El título de cada apartado era la ruta del fichero de origen, no el hecho. El fichero quedaba ordenado por fichero de origen y no por lo que se había aprendido.
- Las citas no tenían contexto. "Board used by T1-Ranger" no se entiende sin leer el hilo.
- La relevancia era forzada. Un cambio para una placa no explica el modelo de negocio.
- La primera línea, "Extractos recopilados por la skill...", era relleno que nadie había pedido.
- Se construyeron los scripts antes de acordar con el usuario cómo debía ser un fichero de tema terminado, y el flujo se explicó con jerga técnica en lugar de con ejemplos.

## Qué debería haber sido

- La IA que lee cada lote redacta cada hecho completo: un título que lo enuncia, una explicación de por qué importa para el tema, una cita con contexto (quién lo dice y cuándo) y las fuentes (fichero local y URL).
- Los ficheros de tema se ordenan por hechos, no por ficheros de origen.
- Antes de escribir ningún script, se acuerda con el usuario un ejemplo real de fichero de tema terminado.
