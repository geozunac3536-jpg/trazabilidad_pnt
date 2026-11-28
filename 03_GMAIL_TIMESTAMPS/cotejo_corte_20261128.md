# Cotejo de los cambios del corte 28/11/2026: PNT, correo y Drive

Hay tres folios con cambios entre las exportaciones oficiales del 16/11/2026 y del 28/11/2026 (ver [`CAMBIOS_20261128.md`](../CAMBIOS_20261128.md)). Para cada uno se cruzan tres fuentes independientes:

1. **Exportación PNT**: estatus, fecha límite y texto de respuesta.
2. **Gmail**: sello de servidor del aviso automático de la PNT o del correo del sujeto obligado.
3. **Drive**: archivo descargado y su `modifiedTime` UTC, en la carpeta `noviembre_finales`. No se movió, renombró ni modificó ningún archivo.

Las horas están en tiempo del centro de México (UTC−6). Los sellos de Gmail también constan en [`cotejo_gmail.csv`](cotejo_gmail.csv); los archivos de Drive, en [`../02_EVIDENCIA_DRIVE/indice_evidencia_drive.csv`](../02_EVIDENCIA_DRIVE/indice_evidencia_drive.csv).

---

## 1. `450024600267526` — Fiscalía General de la República (derechos ARCO, acceso)

| Momento | Fuente | Hecho |
|---|---|---|
| 14/11/2026 | Drive `_Datos_fgr.pdf` | Escrito de solicitud de acceso a datos personales. Firmado electrónicamente el 15/11/2026 a las 02:01:47 UTC. Señala unidades, folios y oficios de referencia, y dice: «Acreditaré mi identidad en la forma y momento que esa Unidad indique». |
| 24/11/2026 | Oficio FGR/UETAG/005765/2026 | Prevención fundada en el art. 46, fracción II, de la LGPDPPSO: «no se cuenta con un documento oficial idóneo que acredite su identidad». |
| 24/11/2026 19:45:27 | Gmail, aviso PNT | «Registro de respuesta» del folio. |
| 24/11/2026 19:46–19:52 | Drive | Descarga del oficio de prevención: 3 copias idénticas de 171,892 bytes. |
| 24/11/2026 19:51:45 | Gmail, `derechos.arco@fgr.org.mx` | Correo «Prevención ARCO \| 450024600267526» con el mismo oficio adjunto. |
| 24/11/2026 20:01–20:14 | Drive | Escrito de desahogo, en sus versiones .tex, PDF y PDF firmado. |
| Corte 28/11 | Exportación PNT | Estatus «En proceso con prevención, sin identidad acreditada». Nueva fecha límite: 22/12/2026. La respuesta registra el texto del desahogo, que remite el escrito firmado con su anexo. |

**Lectura.** La prevención se desahogó unos 30 minutos después de notificada. Desde entonces la carga de actuar recae en la Unidad de Transparencia de la FGR. El oficio no dice qué documento consideraría «idóneo», aunque la solicitud ya había ofrecido acreditar la identidad en la forma que la Unidad indicara.

---

## 2. `340026200227926` — Secretaría de Gobernación (acceso a información)

| Momento | Fuente | Hecho |
|---|---|---|
| 17/11/2026 | Oficio SG/UG/DA/SA/207/2026 (citado) | Respuesta de la Unidad de Gobierno, con base en tres oficios de sus Direcciones Generales Regionales. |
| 25/11/2026 | Oficio SEGOB/UGAJ/DGCCC/6929/2026 | Respuesta de la Unidad de Transparencia. |
| 26/11/2026 21:26:50 | Gmail, aviso PNT | «Registro de respuesta» del folio. |
| 26/11/2026 21:27 | Drive | Descarga de la respuesta en PDF y DOCX, y del escrito adjunto a la solicitud (`PNT_S2_SEGOB_Organizaciones.pdf`, 2 copias). |
| Corte 28/11 | Exportación PNT | Estatus «Terminada». |

**Contenido de la respuesta.** La SEGOB declara que la información «es pública» y remite a cinco comunicados de prensa, del 24 de noviembre al 18 de diciembre de 2025, sobre bloqueos y acuerdos con transportistas.

**Lectura.** La solicitud pidió atender los numerales 1 a 7 por separado. En cada uno, la autoridad debía indicar uno de cuatro supuestos:

- (a) el documento existe y se entrega;
- (b) existe pero está clasificado;
- (c) no se localizó, con la resolución del Comité de Transparencia;
- (d) no corresponde a sus facultades, con la cita de la disposición aplicable.

La respuesta no recorre los numerales ni indica ninguno de esos supuestos. Tampoco se pronuncia sobre los términos de búsqueda: «Recurso Confiable», «R-Control», «Opalo», «lista negra», «boletinaje», entre otros.

El oficio señala un plazo de 15 días para interponer el recurso de revisión (art. 144 LGTAIP), contados desde la notificación. Si se cuentan sólo días hábiles a partir del 27/11/2026, el vencimiento aproximado es el **17/12/2026**. Debe verificarse contra el calendario de días inhábiles del garante.

---

## 3. `340025900101626` — Secretaría de Economía (acceso a información)

| Momento | Fuente | Hecho |
|---|---|---|
| 24/11/2026 | Comité de Transparencia de la SE, 23.ª Sesión Extraordinaria | Aprobó la ampliación de plazo (art. 134 LGTAIP) porque «el área competente se encuentra realizando el proceso de análisis pormenorizado». |
| 24/11/2026 | Oficio de la Unidad de Transparencia (`UT PRORROGA.pdf`) | Notificación de la ampliación. |
| 25/11/2026 12:39:23 | Gmail, aviso PNT | «Registro de respuesta» del folio. |
| 25/11/2026 12:41 | Drive | Descarga del oficio (2 copias idénticas) y del escrito adjunto a la solicitud (`PNT_02_SE_Camaras.pdf`). |
| Corte 28/11 | Exportación PNT | Estatus «En proceso con prórroga». Fecha límite: de 01/12/2026 pasa a 15/12/2026. |

**Lectura.** La ampliación no prejuzga el fondo. El acta de la sesión todavía no está localizada en el expediente; el oficio remite a su futura publicación en el portal de la SE.

---

## Consistencia de las tres fuentes

En los tres folios, el aviso de Gmail antecede por minutos a la descarga en Drive. La exportación del 28/11 refleja el estatus que corresponde a cada documento. No se encontró ninguna discrepancia entre las fuentes.
