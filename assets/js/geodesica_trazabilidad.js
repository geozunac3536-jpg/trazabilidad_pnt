/**
 * Geodésica de trazabilidad PNT — grafo de remisiones y detector de huellas SHA-256
 *
 * Versión revisada del prototipo «GeodesicaTrazabilidadPNT» propuesto por el titular. Cambios:
 * - Los nodos son sujetos obligados (no folios): una remisión va de quien responde a quien nombra como competente,
 *   y cada arista conserva el folio y el fragmento literal que la sustenta.
 * - El índice de huellas admite varios documentos por folio y varios folios por huella.
 * - Los ciclos se identifican por su rotación canónica ordenada (el prototipo ordenaba los nodos y fusionaba ciclos distintos).
 * - No se asignan calificativos a los nodos: se reportan grados, trayectorias y ciclos tal como resultan de los datos.
 * Todo se calcula en el navegador; ningún archivo sale del equipo de quien verifica.
 */
(function (global) {
  "use strict";

  class GeodesicaTrazabilidad {
    constructor(grafo, huellas) {
      this.aristas = (grafo && grafo.aristas) || [];
      this.ady = new Map();
      this.entrada = new Map();
      this.salida = new Map();
      for (const e of this.aristas) {
        for (const n of [e.origen, e.destino]) {
          if (!this.ady.has(n)) this.ady.set(n, []);
          if (!this.entrada.has(n)) { this.entrada.set(n, 0); this.salida.set(n, 0); }
        }
        this.ady.get(e.origen).push(e);
        this.salida.set(e.origen, this.salida.get(e.origen) + 1);
        this.entrada.set(e.destino, this.entrada.get(e.destino) + 1);
      }
      this.huellas = new Map();
      for (const h of (huellas && huellas.huellas) || []) {
        const k = String(h.sha256 || "").trim().toLowerCase();
        if (!/^[0-9a-f]{64}$/.test(k)) continue;
        if (!this.huellas.has(k)) this.huellas.set(k, []);
        this.huellas.get(k).push(h);
      }
    }

    static async sha256DeArchivo(file) {
      const buf = await file.arrayBuffer();
      const dig = await crypto.subtle.digest("SHA-256", buf);
      return Array.from(new Uint8Array(dig), b => b.toString(16).padStart(2, "0")).join("");
    }

    /** Busca una huella completa o un prefijo de al menos 12 caracteres hexadecimales. */
    consultarHuella(texto) {
      const q = String(texto || "").trim().toLowerCase();
      if (!/^[0-9a-f]{12,64}$/.test(q)) return { valida: false, consulta: q, coincidencias: [] };
      if (q.length === 64) return { valida: true, consulta: q, coincidencias: (this.huellas.get(q) || []).map(d => ({ sha256: q, ...d })) };
      const out = [];
      for (const [h, docs] of this.huellas) if (h.startsWith(q)) docs.forEach(d => out.push({ sha256: h, ...d }));
      return { valida: true, consulta: q, coincidencias: out };
    }

    /** Trayectoria mínima de remisiones entre dos sujetos (todas las aristas pesan 1). */
    trayectoria(origen, destino) {
      if (!this.ady.has(origen) || !this.ady.has(destino)) return null;
      const prev = new Map([[origen, null]]);
      const cola = [origen];
      while (cola.length) {
        const u = cola.shift();
        if (u === destino) break;
        for (const e of this.ady.get(u)) if (!prev.has(e.destino)) { prev.set(e.destino, e); cola.push(e.destino); }
      }
      if (!prev.has(destino)) return null;
      const pasos = [];
      for (let v = destino; prev.get(v); v = prev.get(v).origen) pasos.unshift(prev.get(v));
      return pasos;
    }

    /** Ciclos dirigidos simples, cada uno una sola vez (rotación que empieza en el menor nodo). */
    ciclos() {
      const vistos = new Set(), out = [];
      const dfs = (inicio, u, camino) => {
        for (const e of this.ady.get(u) || []) {
          const v = e.destino;
          if (v === inicio && camino.length >= 2) {
            const i = camino.indexOf([...camino].sort()[0]);
            const canon = camino.slice(i).concat(camino.slice(0, i));
            const k = canon.join("→");
            if (!vistos.has(k)) { vistos.add(k); out.push(canon.concat(canon[0])); }
          } else if (!camino.includes(v)) dfs(inicio, v, camino.concat(v));
        }
      };
      for (const n of this.ady.keys()) dfs(n, n, [n]);
      return out;
    }

    grados() {
      return [...this.ady.keys()].map(n => ({ sujeto: n, remite: this.salida.get(n), recibe: this.entrada.get(n) }))
        .sort((a, b) => b.recibe - a.recibe || b.remite - a.remite || a.sujeto.localeCompare(b.sujeto, "es"));
    }
  }

  global.GeodesicaTrazabilidad = GeodesicaTrazabilidad;
})(window);
