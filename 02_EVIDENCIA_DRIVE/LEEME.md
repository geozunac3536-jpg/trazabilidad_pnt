# Índice de evidencia cruda en Google Drive (deduplicado)

`indice_evidencia_drive.csv` relaciona cada folio PNT con los archivos del Drive del titular cuyo **nombre contiene el número de folio original**.

## Método

1. Búsqueda en Drive por título que contiene cada uno de los 121 folios de la exportación oficial (4 lotes de ~30 folios, carpetas `*_pnt`, `*oleada*`, `respuestas_pnt`, `folios_pnt`, etc.).
2. Deduplicación: dos archivos son la misma evidencia si coinciden en **nombre normalizado** (sin sufijos de copia ` (n)`) y **tamaño en bytes**. Se conserva un ID representativo y se reporta el número de copias detectadas.
3. No se descargó ni se publicó el contenido de los archivos: los IDs de Drive son privados y solo sirven al titular para localizar el original.

## Cobertura (corte 16/11/2026)

- Archivos revisados (copias incluidas): 1,540 · evidencias únicas tras deduplicar: 459.
- Folios con al menos un archivo localizado: 121 de 121.
- **Límite:** se recorrieron las primeras 4 páginas (400 resultados) de cada lote; Drive aún reportaba páginas adicionales. El índice es suficiente para vincular cada folio con su evidencia, pero no es un inventario exhaustivo de todas las copias.
- Archivos cuyo nombre no contiene el folio (p. ej. oficios nombrados solo por número interno) no quedan vinculados por este método.

## Columna `metodo_vinculacion` (desde el corte 28/11/2026)

- `nombre_contiene_folio`: es el método original. El nombre del archivo contiene el folio. Se aplica a todas las filas previas y a las nuevas que cumplen esa condición.
- `contenido_verificado_carpeta_noviembre_finales`: el nombre del archivo no contiene el folio completo, pero su texto lo cita expresamente o corresponde al escrito adjunto de la solicitud. Ejemplos: oficios de prórroga y de prevención, y escritos `PNT_*` adjuntos. Todos están en la carpeta `noviembre_finales` del Drive.

Corte 28/11/2026: se agregaron 10 evidencias únicas (14 archivos, contadas las copias) de los folios `450024600267526` (FGR), `340026200227926` (SEGOB) y `340025900101626` (SE). El cotejo con los sellos de Gmail está en [`../03_GMAIL_TIMESTAMPS/cotejo_corte_20261128.md`](../03_GMAIL_TIMESTAMPS/cotejo_corte_20261128.md).
