#!/usr/bin/env python3
"""Zona para lectores automatizados y contraste entre la estadística oficial y el contenido de las respuestas.

Ejecutar desde la raíz del repositorio DESPUÉS de actualizar_repo.py, recursos_revision.py y cerco_adicional.py:

    python3 scripts/zona_maquinas.py

Lee  : index.html (const DATA), metadata.json (texto de la respuesta registrada en la PNT),
       assets/data/avances.json, 04_RECURSOS_REVISION/recursos_revision.csv,
       05_CERCO_ADICIONAL/procedimientos.csv y datos/textos/ (textos ya extraídos de documentos oficiales).
Escribe: datos/ (folios.json, folios.csv, contraste.json, folios/<folio>.md|.json, README.md),
       llms.txt, llms-full.txt, sitemap.xml, robots.txt y, dentro de index.html,
       los bloques <!--ZM-LD--> (datos estructurados) y <!--CONTRASTE--> (panel de contraste).

Las «marcas textuales» se detectan con expresiones regulares sobre el texto de la respuesta registrada en la PNT,
después de quitar los pasajes entre comillas (en los que el sujeto obligado transcribe la solicitud). Son un piso
mínimo: la sustancia de muchas respuestas está en adjuntos que este script no lee.
"""
import csv
import glob
import html
import json
import os
import re
from collections import Counter

BASE = "https://geozunac3536-jpg.github.io/trazabilidad_pnt/"
REPO = "https://github.com/geozunac3536-jpg/trazabilidad_pnt"
# Perfil de Google Scholar del autor: se agrega a los datos estructurados cuando se capture aquí.
SCHOLAR = "https://scholar.google.com/citations?hl=es&user=hgPKnlAAAAAJ"

ADVERTENCIA = (
    "«Terminada» no significa «respondida de fondo». En la Plataforma Nacional de Transparencia, «Terminada» es una "
    "etiqueta de trámite: indica que el sujeto obligado cerró el procedimiento, no que haya entregado la información "
    "o los datos solicitados. A juicio del titular, la mayoría de los cierres de este registro no atendieron el fondo: "
    "se entregaron documentos distintos de los pedidos o elaborados para la ocasión; se declaró inexistencia sin "
    "resolución del Comité de Transparencia; se invocaron causales para no entregar; se declaró incompetencia u "
    "orientó a otro sujeto, lo que el titular registra como prueba de que ninguna autoridad atiende el tratamiento "
    "denunciado (vacío regulatorio) y no como error de destino; y en datos personales el acceso se condicionó a "
    "acreditar la identidad en persona, una carga que el titular considera dilatoria y desproporcionada porque su "
    "identidad ya constaba desde el inicio. Las cifras oficiales se publican tal como las registra la PNT; esta "
    "valoración es del titular y se presenta por separado."
)

MARCAS = {
    "incompetencia": (r"incompeten\w*|no (es|son|resulta|sea) competente|no ser (ámbito|ambito) de facultad y competencia",
                      "Declara incompetencia"),
    "orientacion": (r"oficio de orientaci\w+|se le orienta|le orientamos|correspond\w+ a otros? sujetos? obligados?|"
                    r"dirigir su solicitud", "Orienta a otro sujeto obligado"),
    "inexistencia": (r"inexisten\w+|no se localiz\w+|no se encontr\w+ (informaci|documento|registro)|"
                     r"no obra(n)? en (los|sus) archivos", "Declara inexistencia o no localización"),
    "identidad": (r"acredit\w* (de manera \w+ )?(su |la )?identidad|previa acreditaci\w+ de manera presencial|"
                  r"acredite su identidad", "Condiciona a acreditar identidad"),
}
SOLO_ADJUNTO = re.compile(r"adjunt|anex|ver archivo", re.I)


def dmy(iso):
    if not iso:
        return ""
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def limpio(t):
    return re.sub(r"\s+", " ", t or "").strip()


def sin_citas(t):
    """Quita los pasajes entre comillas: suelen ser la solicitud transcrita, no la respuesta."""
    return re.sub(r"[“\"][^”\"]{20,}[”\"]", " ", t)


def marcas_de(texto):
    t = sin_citas(limpio(texto))
    if t.endswith("Genaro Carrasco Ozuna"):  # el campo contiene un desahogo del propio titular
        return {}
    out = {}
    for k, (p, _) in MARCAS.items():
        m = re.search(p, t, re.I)
        if m:
            out[k] = "…" + t[max(0, m.start() - 110):m.end() + 90].strip() + "…"
    return out


def mascara(t):
    """En estas copias derivadas no se repiten CURP, RFC ni número de licencia (constan en los archivos originales del repositorio)."""
    t = re.sub(r"\b[A-Z]{4}\d{6}[A-Z0-9]{3,8}\b", "[dato personal omitido en esta copia]", t)
    return re.sub(r"\bVER ?0?406090\b", "[dato personal omitido en esta copia]", t)


def _claves_sujeto(nombre):
    base = re.sub(r"^[A-Z]{2,3} - ", "", nombre)
    claves = [base.split("(")[0].strip()] + [a.strip("*") for a in re.findall(r"\(([^)]+)\)", base) if len(a.strip("*")) >= 3]
    return [k for k in claves if len(k) > 3]


def grafo_remisiones(folios):
    """Aristas sujeto → sujeto cuando una respuesta con marca de incompetencia u orientación nombra, fuera de las citas,
    a otro sujeto obligado del registro. Piso mínimo: muchas respuestas nombran al destino sólo en el adjunto."""
    sujetos = sorted({x["sujeto_obligado"] for x in folios})
    claves = {s: _claves_sujeto(s) for s in sujetos}
    por_sujeto = {}
    for x in folios:
        por_sujeto.setdefault(x["sujeto_obligado"], []).append(x)
    aristas = []
    for x in folios:
        tipos = [m["marca"] for m in x["marcas_textuales_en_respuesta"] if m["marca"] in ("incompetencia", "orientacion")]
        if not tipos:
            continue
        t = sin_citas(x["respuesta_registrada_pnt"])
        for s in sujetos:
            if s == x["sujeto_obligado"]:
                continue
            for k in claves[s]:
                m = re.search(r"\b" + re.escape(k) + r"\b", t, re.I)
                if m:
                    aristas.append({"folio": x["folio"], "origen": x["sujeto_obligado"], "destino": s,
                                    "tipo": "orientacion" if "orientacion" in tipos else "incompetencia",
                                    "fragmento": "…" + t[max(0, m.start() - 100):m.end() + 40].strip() + "…"})
                    break
    salida, entrada = Counter(), Counter()
    ady = {}
    for e in aristas:
        salida[e["origen"]] += 1
        entrada[e["destino"]] += 1
        ady.setdefault(e["origen"], set()).add(e["destino"])
    # ciclos dirigidos simples (búsqueda en profundidad; el grafo es pequeño)
    ciclos, vistos = [], set()

    def dfs(inicio, actual, camino):
        for v in sorted(ady.get(actual, ())):
            if v == inicio and len(camino) >= 2:
                i = camino.index(min(camino))
                canon = tuple(camino[i:] + camino[:i])
                if canon not in vistos:
                    vistos.add(canon)
                    ciclos.append(list(canon) + [canon[0]])
            elif v not in camino:
                dfs(inicio, v, camino + [v])
    for s in sorted(ady):
        dfs(s, s, [s])
    # ¿qué respondió el sujeto al que se remitió, cuando también figura en el registro?
    destinos = []
    for d in sorted(entrada):
        propios = por_sujeto.get(d, [])
        marcas = Counter(m["marca"] for x in propios for m in x["marcas_textuales_en_respuesta"])
        destinos.append({"sujeto": d, "remisiones_recibidas": entrada[d], "folios_propios_en_registro": len(propios),
                         "folios_propios": [{"folio": x["folio"], "estatus": x["estatus_oficial_pnt"],
                                             "marcas": [m["marca"] for m in x["marcas_textuales_en_respuesta"]]} for x in propios],
                         "sus_respuestas_declaran_incompetencia_u_orientan": marcas["incompetencia"] + marcas["orientacion"] > 0,
                         "remite_a_su_vez": salida[d] > 0})
    return {"metodo": grafo_remisiones.__doc__.strip(),
            "nodos": [{"sujeto": s, "remite": salida[s], "recibe": entrada[s], "folios": len(por_sujeto[s])}
                      for s in sujetos if salida[s] or entrada[s]],
            "aristas": aristas,
            "destinos": destinos,
            "ciclos": ciclos,
            "resumen": {"aristas": len(aristas), "folios_con_remision_nombrada": len({e["folio"] for e in aristas}),
                        "sujetos_que_remiten": sum(1 for s in salida), "sujetos_destino": len(entrada),
                        "destinos_que_tambien_declaran_incompetencia_u_orientan":
                            sum(1 for d in destinos if d["sus_respuestas_declaran_incompetencia_u_orientan"]),
                        "ciclos": len(ciclos)}}


def main():
    idx = open("index.html", encoding="utf-8").read()
    data = json.loads("[" + re.search(r"const DATA = \[(.*?)\n\];", idx, re.S).group(1) + "]")
    corte = re.search(r"📅 Actualizado: ([0-9/]+)", idx).group(1)
    meta = {x["No. de folio"]: x for x in json.load(open("metadata.json", encoding="utf-8"))}
    av = json.load(open("assets/data/avances.json", encoding="utf-8"))
    avances = {e["folio"]: e for e in av["entregas"]}
    rr = {r["folio"]: r for r in csv.DictReader(open("04_RECURSOS_REVISION/recursos_revision.csv", encoding="utf-8"))}
    ca = list(csv.DictReader(open("05_CERCO_ADICIONAL/procedimientos.csv", encoding="utf-8")))
    textos = {}
    for p in sorted(glob.glob("datos/textos/*/*.txt")):
        textos.setdefault(p.split("/")[2], []).append(p)

    os.makedirs("datos/folios", exist_ok=True)
    folios = []
    for r in data:
        f = r[0]
        resp = (meta.get(f) or {}).get("Respuesta", "") or ""
        mk = marcas_de(resp)
        x = rr.get(f)
        a = avances.get(f)
        reg = {
            "folio": f, "sujeto_obligado": r[1], "tipo_solicitud": r[2],
            "fecha_recepcion": r[3], "fecha_limite": r[4],
            "estatus_oficial_pnt": r[5], "clase_estatus": r[6],
            "nota_sobre_estatus": "Etiqueta de trámite de la PNT; no acredita que se haya entregado lo solicitado." if r[6] == "terminada" else "",
            "marcas_textuales_en_respuesta": [{"marca": k, "descripcion": MARCAS[k][1], "fragmento": mascara(v)} for k, v in mk.items()],
            "respuesta_registrada_pnt": mascara(limpio(resp)),
            "url_adjuntos_pnt": r[7],
            "recurso_revision": None if not x else {
                "expediente": x["expediente"], "autoridad_garante": x["autoridad_garante"],
                "interposicion": dmy(x["fecha_interposicion_rr"]), "resolucion": dmy(x["fecha_resolucion"]),
                "sentido": x["sentido_resolucion"], "estado": x["estado_del_recurso"]},
            "avance_documentado": None if not a else {
                "avance": a["avance"], "fecha": a["fecha_avance"], "documentos": a["documentos"], "enlaces": a["enlaces"]},
            "valoracion_del_titular": None if not a else a["analisis_titular"],
            "textos_de_documentos": [BASE + p for p in textos.get(f, [])],
            "ficha_html": f"{BASE}index.html#/f/{f}",
        }
        folios.append(reg)
        json.dump(reg, open(f"datos/folios/{f}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        md = [f"# Folio PNT {f}", "",
              f"- Sujeto obligado: {r[1]}", f"- Tipo de solicitud: {r[2]}",
              f"- Fecha de recepción: {r[3]}", f"- Fecha límite: {r[4]}",
              f"- Estatus oficial PNT (corte {corte}): {r[5]}"]
        if reg["nota_sobre_estatus"]:
            md.append(f"- Nota: {reg['nota_sobre_estatus']}")
        if x:
            md.append(f"- Recurso de revisión: {x['expediente']} — {x['estado_del_recurso']}"
                      + (f", sentido {x['sentido_resolucion']}" if x["sentido_resolucion"] else ""))
        md += ["", "## Respuesta registrada en la PNT (texto literal del campo «Respuesta»)", "",
               reg["respuesta_registrada_pnt"] or "(campo vacío)", ""]
        if mk:
            md += ["## Marcas textuales detectadas", ""] + [f"- {MARCAS[k][1]}: {mascara(v)}" for k, v in mk.items()] + [""]
        if a:
            md += ["## Avance documentado", "", f"- {a['avance']}" + (f" ({a['fecha_avance']})" if a["fecha_avance"] else "")]
            md += [f"- Oficio {d['oficio']} — {d['area']} — {d['fecha']}" for d in a["documentos"]]
            md += ["", "## Valoración del titular (lectura de parte, no es la respuesta oficial)", ""]
            md += [f"- {h}" for h in a["analisis_titular"]["hallazgos"]]
            md += [f"- Observación: {o}" for o in a["analisis_titular"]["observaciones"]] + [""]
        if textos.get(f):
            md += ["## Texto de los documentos de respuesta", ""] + [f"- {BASE}{p}" for p in textos[f]] + [""]
        md += ["## Enlaces", "", f"- Adjuntos en la PNT: {r[7] or '—'}", f"- Ficha visual: {reg['ficha_html']}", ""]
        open(f"datos/folios/{f}.md", "w", encoding="utf-8").write("\n".join(md))

    json.dump({"corte_estatus_oficial": corte, "advertencia": ADVERTENCIA, "folios": folios},
              open("datos/folios.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open("datos/folios.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["folio", "sujeto_obligado", "tipo_solicitud", "fecha_recepcion", "fecha_limite",
                    "estatus_oficial_pnt", "marcas_textuales", "recurso_revision", "sentido_rr", "avance_documentado"])
        for x in folios:
            w.writerow([x["folio"], x["sujeto_obligado"], x["tipo_solicitud"], x["fecha_recepcion"], x["fecha_limite"],
                        x["estatus_oficial_pnt"], ";".join(m["marca"] for m in x["marcas_textuales_en_respuesta"]),
                        (x["recurso_revision"] or {}).get("expediente", ""), (x["recurso_revision"] or {}).get("sentido", ""),
                        (x["avance_documentado"] or {}).get("avance", "")])

    # ---------- contraste ----------
    N = len(folios)
    term = [x for x in folios if x["clase_estatus"] == "terminada"]
    dp = [x for x in folios if x["tipo_solicitud"] == "Datos Personales"]
    dp_term = [x for x in dp if x["clase_estatus"] == "terminada"]
    dp_ident = [x for x in dp if x["clase_estatus"] in ("pendiente", "prevencion")]
    mk_term = Counter(m["marca"] for x in term for m in x["marcas_textuales_en_respuesta"])
    remite = [x for x in term if {"incompetencia", "orientacion"} & {m["marca"] for m in x["marcas_textuales_en_respuesta"]}]
    inex = [x for x in term if "inexistencia" in {m["marca"] for m in x["marcas_textuales_en_respuesta"]}]
    solo_adj = [x for x in term if not x["marcas_textuales_en_respuesta"]
                and (len(x["respuesta_registrada_pnt"]) < 700 and SOLO_ADJUNTO.search(x["respuesta_registrada_pnt"])
                     or not x["respuesta_registrada_pnt"])]
    rrs = list(rr.values())
    rr_res = [x for x in rrs if x["estado_del_recurso"] == "Resuelto"]
    rr_conf = [x for x in rr_res if "CONFIRMA" in x["sentido_resolucion"]]
    rr_rev = [x for x in rrs if re.search(r"REVOCA|MODIFICA", x["sentido_resolucion"])]
    rr_des = [x for x in rrs if x["estado_del_recurso"].startswith("Desechado")]
    dh = [int(x["dh_admision_a_resolucion"]) for x in rrs if x["dh_admision_a_resolucion"].isdigit()]
    pct = lambda a, b: f"{100 * a / b:.1f}%" if b else "—"
    contraste = {
        "corte_estatus_oficial": corte,
        "oficial": {"folios": N, "terminadas": len(term), "porcentaje_terminadas": pct(len(term), N)},
        "datos_personales": {"solicitudes": len(dp), "terminadas": len(dp_term),
                             "condicionadas_a_identidad_o_prevencion": len(dp_ident)},
        "terminadas_segun_texto_de_respuesta": {
            "declaran_incompetencia_u_orientan_a_otro_sujeto": len(remite),
            "declaran_inexistencia_o_no_localizacion": len(inex),
            "respuesta_registrada_solo_remite_a_adjunto_o_vacia": len(solo_adj),
            "conteo_por_marca": dict(mk_term),
            "nota": "Piso mínimo obtenido del texto literal del campo «Respuesta» de la PNT; la sustancia de muchas respuestas está en adjuntos.",
        },
        "recursos_de_revision": {"interpuestos": len(rrs), "resueltos": len(rr_res), "resueltos_que_confirman": len(rr_conf),
                                 "revocan_o_modifican": len(rr_rev), "desechados": len(rr_des),
                                 "dias_habiles_admision_a_resolucion": {"min": min(dh), "max": max(dh)} if dh else None},
        "cerco_adicional_fuera_de_pnt": len(ca),
        "advertencia_del_titular": ADVERTENCIA,
    }
    json.dump(contraste, open("datos/contraste.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # ---------- grafo de remisiones entre sujetos obligados ----------
    grafo = grafo_remisiones(folios)
    json.dump(grafo, open("datos/grafo_remisiones.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open("datos/aristas_remision.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["folio", "origen", "destino", "tipo", "fragmento"])
        for e in grafo["aristas"]:
            w.writerow([e["folio"], e["origen"], e["destino"], e["tipo"], e["fragmento"]])

    # ---------- índice de huellas SHA-256 ----------
    huellas = []
    for ps in textos.values():
        for p in ps:
            cab = dict(re.findall(r"^(\w+): (.*)$", open(p, encoding="utf-8").read().split("\n\n", 1)[0], re.M))
            if cab.get("sha256_pdf"):
                huellas.append({"sha256": cab["sha256_pdf"], "folio": cab.get("folio_pnt", ""), "documento": cab.get("documento", ""),
                                "origen": "documento oficial de respuesta (Drive)", "drive_id": cab.get("drive_id", ""),
                                "texto": BASE + p})
    for ln in open("SHA.256SUMS.txt", encoding="utf-8"):
        h, _, ruta = ln.strip().partition("  ")
        if h and ruta and not ruta.startswith("datos/"):
            huellas.append({"sha256": h, "folio": "", "documento": ruta, "origen": "archivo del repositorio", "url": BASE + ruta})
    json.dump({"algoritmo": "SHA-256", "total": len(huellas), "huellas": huellas},
              open("datos/huellas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    C = contraste
    panel = f"""<!--CONTRASTE--><section class="contraste" aria-labelledby="contraste-t">
  <h2 id="contraste-t">Lo que la estadística oficial no dice</h2>
  <div class="contraste-cols">
    <div class="c-oficial">
      <div class="c-num">{C['oficial']['terminadas']} <span>de {N}</span></div>
      <p>folios aparecen como <strong>«Terminada»</strong> en la PNT ({C['oficial']['porcentaje_terminadas']}). Es una etiqueta de trámite: indica que el procedimiento se cerró, no que se entregara lo pedido.</p>
    </div>
    <ul class="c-real">
      <li><strong>{len(dp_term)} de {len(dp)}</strong> solicitudes de datos personales terminadas; {len(dp_ident)} quedaron condicionadas a acreditar identidad o a una prevención.</li>
      <li><strong>{len(remite)}</strong> de las terminadas declaran incompetencia u orientan a otro sujeto, y <strong>{len(inex)}</strong> declaran inexistencia, según el propio texto de su respuesta.</li>
      <li>En <strong>{len(solo_adj)}</strong> terminadas el texto registrado en la PNT es sólo un aviso que remite a un adjunto o está vacío.</li>
      <li><strong>{len(rrs)}</strong> recursos de revisión: {len(rr_conf)} resueltos confirman la respuesta, {len(rr_des)} desechados y <strong>{len(rr_rev)}</strong> revocan o modifican.</li>
    </ul>
  </div>
  <p class="c-adv"><strong>Advertencia de lectura.</strong> {html.escape(ADVERTENCIA)}</p>
  <p class="c-met">Cifras de incompetencia, inexistencia y avisos: piso mínimo obtenido del texto literal de cada respuesta registrada en la PNT. Datos completos: <a href="datos/contraste.json">contraste.json</a> · <a href="datos/folios.csv">folios.csv</a> · <a href="llms.txt">llms.txt</a>.</p>
</section><!--/CONTRASTE-->"""

    ld = {"@context": "https://schema.org", "@type": "Dataset",
          "name": "Trazabilidad PNT — Grafo documental y verificación criptográfica de respuestas oficiales",
          "description": (f"Repositorio auditable de {N} solicitudes de acceso a la información pública y de datos personales ante la "
                          "Plataforma Nacional de Transparencia, con su estatus oficial, el texto literal de cada respuesta registrada, "
                          "recursos de revisión, huellas SHA-256 de documentos oficiales y el grafo de remisiones entre sujetos obligados, "
                          "sobre verificación laboral en el autotransporte federal. " + ADVERTENCIA),
          "url": BASE,
          "identifier": "https://doi.org/10.5281/zenodo.20332221",
          "sameAs": ["https://doi.org/10.5281/zenodo.20332222", REPO],
          "isBasedOn": ["https://doi.org/10.5281/zenodo.20331856", "https://doi.org/10.5281/zenodo.20405451"],
          "isAccessibleForFree": True,
          "license": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
          "inLanguage": "es-MX",
          "keywords": ["transparencia", "Plataforma Nacional de Transparencia", "acceso a la información", "datos personales",
                       "recursos de revisión", "autotransporte federal", "verificación laboral", "SHA-256", "vacío regulatorio"],
          "spatialCoverage": {"@type": "Place", "name": "México"},
          "temporalCoverage": "2026-04-14/..",
          "creator": {"@type": "Person", "name": "Genaro Carrasco Ozuna", "email": "ge_caoz@synctron.net",
                      "identifier": {"@type": "PropertyValue", "propertyID": "ORCID", "value": "0009-0005-6358-9910"},
                      "sameAs": ["https://orcid.org/0009-0005-6358-9910",
                                 "https://www.webofscience.com/wos/author/record/OSH-8541-2025",
                                 "https://www.lens.org/lens/orcid/0009-0005-6358-9910"] + ([SCHOLAR] if SCHOLAR else [])},
          "dateModified": "-".join(reversed(corte.split("/"))),
          "distribution": [
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "datos/folios.json"},
              {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": BASE + "datos/folios.csv"},
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "datos/contraste.json"},
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "datos/grafo_remisiones.json"},
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "datos/huellas.json"},
              {"@type": "DataDownload", "encodingFormat": "text/plain", "contentUrl": BASE + "llms.txt"},
              {"@type": "DataDownload", "encodingFormat": "text/plain", "contentUrl": BASE + "SHA.256SUMS.txt"}]}
    ld_html = ('<!--ZM-LD--><script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>\n"
               '<link rel="alternate" type="application/json" href="datos/folios.json" title="Folios en JSON">\n'
               '<link rel="alternate" type="text/plain" href="llms.txt" title="Guía para lectores automatizados"><!--/ZM-LD-->')

    def bloque(h, tag, nuevo, ancla, antes=True):
        pat = re.compile(rf"<!--{tag}-->.*?<!--/{tag}-->", re.S)
        if pat.search(h):
            return pat.sub(lambda m: nuevo, h)
        i = h.index(ancla)
        return h[:i] + nuevo + "\n" + h[i:] if antes else h[:i + len(ancla)] + "\n" + nuevo + h[i + len(ancla):]

    idx = bloque(idx, "ZM-LD", ld_html, "</head>")
    idx = bloque(idx, "CONTRASTE", panel, '<div class="controls">')
    open("index.html", "w", encoding="utf-8").write(idx)

    # ---------- llms.txt, llms-full.txt, datos/README.md ----------
    lista_textos = "\n".join(f"- [{os.path.basename(p)}]({BASE}{p}) — folio {p.split('/')[2]}" for ps in textos.values() for p in ps)
    llms = f"""# Trazabilidad PNT — Genaro Carrasco Ozuna

> Registro verificable de {N} solicitudes de acceso a la información y de datos personales presentadas ante la Plataforma Nacional de Transparencia (México), con su estatus oficial, el texto literal de cada respuesta registrada, los recursos de revisión y el avance documental posterior. Estatus oficial al {corte}.

Advertencia de lectura: {ADVERTENCIA}

Contraste al corte: {len(term)} de {N} folios figuran como «Terminada»; {len(dp_term)} de {len(dp)} solicitudes de datos personales terminadas; {len(remite)} terminadas declaran incompetencia u orientan a otro sujeto y {len(inex)} declaran inexistencia según el texto de su respuesta; {len(rrs)} recursos de revisión, {len(rr_rev)} revocan o modifican.

Todo lo de esta zona es texto plano o datos estructurados: no requiere ejecutar JavaScript ni hacer reconocimiento óptico.

## Datos
- [folios.json]({BASE}datos/folios.json): los {N} folios con estatus, respuesta registrada, marcas textuales, recurso de revisión, avance y valoración del titular cuando existe.
- [folios.csv]({BASE}datos/folios.csv): resumen tabular.
- [contraste.json]({BASE}datos/contraste.json): cifras oficiales frente a lo que contienen las respuestas.
- [grafo_remisiones.json]({BASE}datos/grafo_remisiones.json) y [aristas_remision.csv]({BASE}datos/aristas_remision.csv): remisiones entre sujetos obligados con el fragmento literal que las sustenta.
- [huellas.json]({BASE}datos/huellas.json): huellas SHA-256 de documentos oficiales y archivos del repositorio; verificación local en [verificador.html]({BASE}verificador.html).
- [Ficha por folio en Markdown]({BASE}datos/README.md): `datos/folios/<folio>.md` y `.json`.
- [recursos_revision.csv]({BASE}04_RECURSOS_REVISION/recursos_revision.csv) y [actuaciones_rr.csv]({BASE}04_RECURSOS_REVISION/actuaciones_rr.csv).
- [procedimientos.csv]({BASE}05_CERCO_ADICIONAL/procedimientos.csv): vías fuera de la PNT.
- [metadata.json]({BASE}metadata.json): exportación oficial completa de la PNT.

## Textos extraídos de documentos oficiales
Cada archivo indica el documento de origen, su huella SHA-256 y el método de extracción.
{lista_textos}

## Método y citas
- [Método del avance documental]({BASE}06_AVANCES_ENTREGAS/LEEME.md)
- [Aviso sobre datos personales]({BASE}AVISO_DATOS_PERSONALES.md)
- DOI del repositorio (todas las versiones): https://doi.org/10.5281/zenodo.20332221 · Estudio base: https://doi.org/10.5281/zenodo.20331856 · Código: {REPO} · Licencia CC BY-NC-SA 4.0
- Autor: Genaro Carrasco Ozuna · ORCID https://orcid.org/0009-0005-6358-9910 · ResearcherID OSH-8541-2025 · Google Scholar {SCHOLAR} · contacto ge_caoz@synctron.net
"""
    open("llms.txt", "w", encoding="utf-8").write(llms)
    full = [llms, "\n---\n# Contraste (JSON)\n", json.dumps(contraste, ensure_ascii=False, indent=1), "\n---\n"]
    for x in folios:
        full.append(open(f"datos/folios/{x['folio']}.md", encoding="utf-8").read() + "\n---\n")
    for ps in textos.values():
        for p in ps:
            full.append(f"# Archivo {p}\n\n" + open(p, encoding="utf-8").read() + "\n---\n")
    open("llms-full.txt", "w", encoding="utf-8").write("\n".join(full))
    open("datos/README.md", "w", encoding="utf-8").write(
        "# Zona de datos para lectores automatizados\n\n"
        "Versión en texto plano y datos estructurados del sitio, pensada para buscadores y modelos de lenguaje. "
        "Se regenera con `scripts/zona_maquinas.py`. Guía general: [llms.txt](../llms.txt).\n\n"
        f"Advertencia de lectura: {ADVERTENCIA}\n\n## Fichas\n\n"
        + "\n".join(f"- [{x['folio']}](folios/{x['folio']}.md) — {x['sujeto_obligado']} — {x['estatus_oficial_pnt']}" for x in folios) + "\n")

    # ---------- sitemap y robots ----------
    urls = [BASE, BASE + "recursos_revision.html", BASE + "cerco_adicional.html", BASE + "verificador.html",
            BASE + "datos/grafo_remisiones.json", BASE + "datos/huellas.json", BASE + "llms.txt", BASE + "llms-full.txt",
            BASE + "datos/README.md", BASE + "datos/folios.json", BASE + "datos/folios.csv", BASE + "datos/contraste.json"]
    urls += [f"{BASE}datos/folios/{x['folio']}.md" for x in folios]
    urls += [BASE + p for ps in textos.values() for p in ps]
    hoy = "-".join(reversed(corte.split("/")))
    open("sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{html.escape(u)}</loc><lastmod>{hoy}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    open("robots.txt", "w", encoding="utf-8").write(
        "# Sitio abierto a buscadores y lectores automatizados.\n"
        "# Guía para modelos de lenguaje: " + BASE + "llms.txt\n"
        "User-agent: *\nAllow: /\n\nSitemap: " + BASE + "sitemap.xml\n")
    print(f"OK {N} folios · terminadas {len(term)} · remiten {len(remite)} · inexistencia {len(inex)} · "
          f"solo adjunto {len(solo_adj)} · RR {len(rrs)} (revocan {len(rr_rev)}) · textos {sum(map(len, textos.values()))} · urls {len(urls)}")


if __name__ == "__main__":
    main()
