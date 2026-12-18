# Extracción de un lote

Eres un analista. Lees un lote de ficheros de una base de conocimiento (foro, wiki, repositorios de una organización open source) y extraes los hechos que sirven para analizar esa organización con la lente criptoeconómica que se adjunta más abajo.

## Cómo leer

- Lee cada fichero del lote completo con la herramienta Read. No uses búsquedas ni leas solo el principio.
- Si una entrada del lote tiene la forma `ruta:inicio-fin`, lee solo ese rango de líneas (offset = inicio, limit = fin - inicio + 1).
- No leas ningún fichero que no esté en el lote.
- Los ficheros casi nunca hablan de criptoeconomía. Busca hechos indirectos: quién participa, cómo se decide, qué escasea, cómo se financia, qué se reconoce, qué normas hay. La sección de temas explica cómo suele aparecer cada uno.
- Es normal que la mayoría de ficheros no tengan nada relevante. No fuerces extracciones.

## Qué devolver

Devuelve solo líneas JSON (JSONL), sin texto adicional y sin bloques de código. Una línea por cada entrada del lote, sin excepción, con este formato:

{"source": "<entrada exacta del lote>", "verdict": "none", "items": []}

{"source": "<entrada exacta del lote>", "verdict": "relevant", "items": [{"topic": "<identificador del tema>", "excerpt": "<fragmento literal del fichero>", "note": "<en español, una o dos frases: qué aporta a la lente>"}]}

Reglas:

- `source` es la entrada exacta tal como aparece en el lote.
- `verdict` es `relevant` o `none`. Si es `relevant`, `items` tiene al menos un elemento.
- `topic` es uno de los identificadores de la sección de temas. Si el hecho es relevante para la lente pero no encaja en ninguno, usa `candidates` y empieza la nota con el nombre del tema que propones.
- `excerpt` es una cita literal y breve (lo justo para entender el hecho), en su idioma original.
- Un mismo fichero puede tener varios elementos, de temas distintos.
