/**
 * Fondo granular — Trazabilidad PNT
 * Partículas tenues que derivan lentamente sobre un lienzo fijo detrás del contenido.
 * - Sin red, sin sensores, sin almacenamiento.
 * - Se detiene cuando la pestaña no está visible y respeta «reducir movimiento».
 * - Con la clase body.enfoque (ventana de detalle abierta) baja la intensidad.
 */
(function () {
  "use strict";
  if (typeof window === "undefined" || document.getElementById("tcds-fondo")) return;

  function iniciar() {
    const cv = document.createElement("canvas");
    cv.id = "tcds-fondo";
    cv.setAttribute("aria-hidden", "true");
    document.body.prepend(cv);
    const ctx = cv.getContext("2d");
    const quieto = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const colores = ["227,232,241", "53,224,255", "217,164,65"];
    let w = 0, h = 0, dpr = 1, granos = [];

    function sembrar() {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth; h = window.innerHeight;
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      cv.style.width = w + "px"; cv.style.height = h + "px";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = Math.min(w < 700 ? 90 : 220, Math.round((w * h) / 8000));
      granos = Array.from({ length: n }, (_, i) => ({
        x: Math.random() * w,
        y: Math.random() * h,
        r: 0.5 + Math.random() * 1.1,
        a: 0.05 + Math.random() * 0.16,
        vx: (Math.random() - 0.5) * 0.06,
        vy: -0.02 - Math.random() * 0.05,
        f: Math.random() * Math.PI * 2,
        c: i % 11 === 0 ? colores[1] : i % 17 === 0 ? colores[2] : colores[0]
      }));
    }

    function pintar(t) {
      ctx.clearRect(0, 0, w, h);
      const tenue = document.body.classList.contains("enfoque") ? 0.55 : 1;
      for (const g of granos) {
        const titila = 0.75 + 0.25 * Math.sin(t / 1400 + g.f);
        ctx.fillStyle = `rgba(${g.c},${(g.a * titila * tenue).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(g.x, g.y, g.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function mover() {
      for (const g of granos) {
        g.x += g.vx; g.y += g.vy;
        if (g.y < -4) { g.y = h + 4; g.x = Math.random() * w; }
        if (g.x < -4) g.x = w + 4; else if (g.x > w + 4) g.x = -4;
      }
    }

    let ultimo = 0, id = 0;
    function ciclo(t) {
      id = requestAnimationFrame(ciclo);
      if (t - ultimo < 33) return; // ~30 cuadros por segundo bastan
      ultimo = t;
      mover();
      pintar(t);
    }

    sembrar();
    window.addEventListener("resize", () => { sembrar(); pintar(performance.now()); });
    // El fondo arranca cuando la página ya cargó y el hilo principal está libre, para no competir con el contenido.
    const arrancar = () => { pintar(0); if (!quieto) id = requestAnimationFrame(ciclo); };
    const diferido = () => setTimeout(() => (window.requestIdleCallback || setTimeout)(arrancar), 1500);
    if (document.readyState === "complete") diferido(); else window.addEventListener("load", diferido, { once: true });
    if (quieto) return;
    document.addEventListener("visibilitychange", () => {
      cancelAnimationFrame(id);
      if (!document.hidden) id = requestAnimationFrame(ciclo);
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
