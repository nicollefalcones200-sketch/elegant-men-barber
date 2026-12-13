// ==========================================================
// DASHBOARD ANALÍTICO - ELEGANT MEN BARBER
// Consume:  /api/dashboard   (indicadores transaccionales, MySQL en vivo)
//           /api/analitica   (resultados de los modelos de minería de datos - Python)
// Todo texto que viene de la BD se inserta con textContent (nunca innerHTML).
// ==========================================================

const $ = id => document.getElementById(id);

const COLORES = {
    'Leales VIP': '#c9a227', 'Regulares': '#3fb8af', 'En riesgo': '#f0a04b',
    'Perdidos': '#e0675a', 'Nuevos u ocasionales': '#9b7fd1'
};
const EXTRA = ['#6fa8dc', '#b6d7a8', '#d5a6bd', '#999999'];
function colorSeg(nombre) {
    const base = String(nombre).replace(/ \(\d+\)$/, '');
    return COLORES[base] || EXTRA[Math.abs(hash(nombre)) % EXTRA.length];
}
function hash(s) { let h = 0; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) | 0; return h; }

Chart.defaults.color = '#cfcfcf';
Chart.defaults.borderColor = 'rgba(255,255,255,0.08)';
Chart.defaults.font.family = 'Arial, sans-serif';
Chart.defaults.maintainAspectRatio = false;

let datos = null;
let graficos = {};
let renderizado = new Set();
let tabActiva = 'tab-resumen';
let mostrados = 25;

function el(tag, texto, clase) {
    const e = document.createElement(tag);
    if (texto !== undefined && texto !== null) e.textContent = texto;
    if (clase) e.className = clase;
    return e;
}
function fila(valores) {
    const tr = document.createElement('tr');
    valores.forEach(v => {
        if (v instanceof Node) { const td = el('td'); td.appendChild(v); tr.appendChild(td); }
        else tr.appendChild(el('td', v === null || v === undefined || v === '' ? '–' : v));
    });
    return tr;
}
const pct = (x, d = 1) => (x * 100).toFixed(d) + '%';
const dinero = x => '$' + Number(x).toFixed(2);

function grafico(id, config) {
    if (graficos[id]) graficos[id].destroy();
    graficos[id] = new Chart($(id), config);
}

// ---------------------------------------------------------
// 1. Indicadores transaccionales (tabla en vivo)
// ---------------------------------------------------------
async function cargarBasico() {
    const r = await fetch('/api/dashboard');
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || 'Error al cargar indicadores');

    $('totalClientes').textContent = d.totalClientes;
    $('totalServicios').textContent = d.totalServicios;
    $('totalAtenciones').textContent = d.totalAtenciones;
    $('totalIngresos').textContent = dinero(d.ingresosHoy);
    $('resumenGeneral').textContent =
        `La barbería cuenta con ${d.totalClientes} clientes activos, ${d.totalServicios} servicios disponibles y ` +
        `${d.totalAtenciones} atenciones registradas. Los ingresos de hoy suman ${dinero(d.ingresosHoy)}.`;

    const tbody = $('tablaUltimasAtenciones');
    tbody.replaceChildren();
    if (!d.ultimasAtenciones || !d.ultimasAtenciones.length) {
        tbody.appendChild(fila(['No hay atenciones registradas.', '', '', '', '']));
        return;
    }
    d.ultimasAtenciones.forEach(a =>
        tbody.appendChild(fila([a.cliente, a.servicio, dinero(a.precio), a.fecha, a.barbero])));
}

// ---------------------------------------------------------
// 2. Modelos de minería de datos (Python)
// ---------------------------------------------------------
async function cargarModelos(reentrenar = false) {
    const btnA = $('btnActualizar'), btnR = $('btnReentrenar');
    btnA.disabled = btnR.disabled = true;
    $('mensajeError').hidden = true;
    $('estadoModelos').textContent = reentrenar
        ? 'Reentrenando todos los modelos con los datos actuales de MySQL… (unos segundos)'
        : 'Consultando modelos. Si hay datos nuevos en la base de datos se reentrenan automáticamente (unos segundos)…';
    try {
        const r = await fetch('/api/analitica' + (reentrenar ? '/reentrenar' : ''),
            { method: reentrenar ? 'POST' : 'GET' });
        const d = await r.json();
        if (!r.ok) throw new Error(d.error || 'Error en el servicio de minería de datos');
        datos = d;
        pintarEstado();
        iniciarUI();
    } catch (e) {
        $('estadoModelos').textContent = 'No se pudieron cargar los modelos de minería de datos.';
        $('mensajeError').textContent = e.message;
        $('mensajeError').hidden = false;
        // Sin modelos igual se muestran los indicadores transaccionales
        $('tab-resumen').hidden = false;
        document.querySelectorAll('#tab-resumen .rejilla').forEach(r => { r.hidden = true; });
    } finally {
        btnA.disabled = btnR.disabled = false;
    }
}

function pintarEstado() {
    const origen = datos.recalculado
        ? 'Modelos REENTRENADOS ahora con los datos actuales.'
        : 'Sin cambios en la base de datos desde el último entrenamiento.';
    $('estadoModelos').textContent =
        `${origen} Calculado: ${datos.generado_en} (${datos.segundos}s) · Datos hasta ${datos.fecha_referencia} · ` +
        `${datos.resumen.clientes_con_historial} clientes con historial, ${datos.resumen.atenciones} atenciones.`;
}

function iniciarUI() {
    Object.values(graficos).forEach(g => g.destroy());
    graficos = {};
    renderizado = new Set();
    document.querySelectorAll('#tab-resumen .rejilla').forEach(r => { r.hidden = false; });
    $('kpiMl').hidden = false;
    $('pestanas').hidden = false;
    prepararFiltros();
    actualizarKpis();
    mostrarTab(tabActiva);
}

// ---------------------------------------------------------
// Pestañas
// ---------------------------------------------------------
const RENDER = {
    'tab-resumen': renderResumen, 'tab-segmentos': renderSegmentos, 'tab-abandono': renderAbandono,
    'tab-reglas': renderReglas, 'tab-etl': renderEtl
};
function mostrarTab(id) {
    tabActiva = id;
    document.querySelectorAll('.panel').forEach(p => { p.hidden = p.id !== id; });
    document.querySelectorAll('#pestanas button').forEach(b =>
        b.classList.toggle('activa', b.dataset.tab === id));
    if (datos && !renderizado.has(id)) { RENDER[id](); renderizado.add(id); }
}
document.querySelectorAll('#pestanas button').forEach(b =>
    b.addEventListener('click', () => mostrarTab(b.dataset.tab)));

// ---------------------------------------------------------
// KPIs de minería (dependen del umbral elegido)
// ---------------------------------------------------------
function listaRiesgo() {
    const u = Number($('umbral').value) / 100;
    const seg = $('filtroSeg').value;
    const txt = $('filtroTexto').value.trim().toLowerCase();
    const sinPerdidos = $('ocultarPerdidos').checked;
    return datos.riesgo.filter(c =>
        c.prob >= u &&
        (!seg || c.segmento === seg) &&
        (!sinPerdidos || c.recencia <= 150) &&
        (!txt || c.cliente.toLowerCase().includes(txt) || String(c.telefono).includes(txt)));
}
function actualizarKpis() {
    const u = Number($('umbral').value) / 100;
    const sinPerdidos = $('ocultarPerdidos').checked;
    const base = datos.riesgo.filter(c => c.prob >= u && (!sinPerdidos || c.recencia <= 150));
    $('kpiRiesgo').textContent = base.length;
    $('kpiRiesgoSub').textContent = `riesgo ≥ ${Math.round(u * 100)}%` + (sinPerdidos ? ' · aún recuperables' : '');
    $('kpiDinero').textContent = dinero(base.reduce((s, c) => s + c.gasto, 0));
    const m = datos.abandono.metricas_test;
    $('kpiAuc').textContent = m.roc_auc.toFixed(3);
    $('kpiAucSub').textContent = `${datos.abandono.mejor_modelo} · F1 ${m.f1.toFixed(2)}`;
    $('kpiSil').textContent = datos.segmentacion.silueta.toFixed(3);
    $('kpiSilSub').textContent = `K = ${datos.segmentacion.k} segmentos`;
}

// ---------------------------------------------------------
// Pestaña: resumen y tendencias
// ---------------------------------------------------------
function renderResumen() {
    const t = datos.tendencias;
    grafico('gMensual', {
        data: {
            labels: t.mensual.map(m => m.mes),
            datasets: [
                { type: 'bar', label: 'Visitas', data: t.mensual.map(m => m.visitas), backgroundColor: 'rgba(63,184,175,.55)', yAxisID: 'y' },
                { type: 'line', label: 'Ingresos ($)', data: t.mensual.map(m => m.ingresos), borderColor: '#c9a227', backgroundColor: '#c9a227', tension: .25, yAxisID: 'y1' }
            ]
        },
        options: { scales: { y: { title: { display: true, text: 'Visitas' } }, y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: 'Ingresos ($)' } }, x: { ticks: { maxRotation: 60 } } } }
    });
    grafico('gServicios', {
        type: 'bar',
        data: { labels: t.servicios.map(s => s.servicio), datasets: [{ label: 'Atenciones', data: t.servicios.map(s => s.visitas), backgroundColor: '#c9a227' }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false } } }
    });
    grafico('gDias', {
        type: 'bar',
        data: { labels: t.dia_semana.map(d => d.dia), datasets: [{ label: 'Visitas', data: t.dia_semana.map(d => d.visitas), backgroundColor: '#3fb8af' }] },
        options: { plugins: { legend: { display: false } } }
    });
    grafico('gBarberos', {
        type: 'bar',
        data: { labels: t.barberos.map(b => b.barbero), datasets: [{ label: 'Atenciones', data: t.barberos.map(b => b.visitas), backgroundColor: '#9b7fd1' }] },
        options: { plugins: { legend: { display: false } } }
    });
}

// ---------------------------------------------------------
// Pestaña: segmentación (K-Means)
// ---------------------------------------------------------
function renderSegmentos() {
    const s = datos.segmentacion;
    const nombres = s.segmentos.map(x => x.nombre);

    grafico('gPca', {
        type: 'scatter',
        data: {
            datasets: nombres.map(n => ({
                label: n, data: s.puntos.filter(p => p.s === n).map(p => ({ x: p.x, y: p.y, c: p.c })),
                backgroundColor: colorSeg(n) + 'cc', pointRadius: 3.5
            }))
        },
        options: {
            plugins: { tooltip: { callbacks: { label: ctx => `${ctx.raw.c} · ${ctx.dataset.label}` } } },
            scales: { x: { title: { display: true, text: `Componente 1 (${pct(s.varianza_pca[0], 0)} de la varianza)` } },
                      y: { title: { display: true, text: `Componente 2 (${pct(s.varianza_pca[1], 0)})` } } }
        }
    });
    $('notaPca').textContent = `Variables usadas: ${s.variables.join(', ')} (recortadas por IQR y estandarizadas). ` +
        `Las dos componentes explican ${pct(s.varianza_pca[0] + s.varianza_pca[1], 0)} de la varianza.`;

    grafico('gSegDona', {
        type: 'doughnut',
        data: { labels: nombres, datasets: [{ data: s.segmentos.map(x => x.clientes), backgroundColor: nombres.map(colorSeg), borderColor: '#1c1c1c' }] },
        options: { plugins: { legend: { position: 'right' } } }
    });

    grafico('gSilueta', {
        type: 'line',
        data: {
            labels: s.barrido_k.map(b => 'K=' + b.k),
            datasets: [{
                label: 'Coeficiente de silueta', data: s.barrido_k.map(b => b.silueta), borderColor: '#3fb8af',
                pointRadius: s.barrido_k.map(b => b.k === s.k ? 9 : 4),
                pointBackgroundColor: s.barrido_k.map(b => b.k === s.k ? '#c9a227' : '#3fb8af')
            }]
        },
        options: { plugins: { legend: { display: false } } }
    });
    $('notaK').textContent = `Se eligió K = ${s.k} (mejor silueta entre 3 y 6 grupos, para obtener segmentos accionables). ` +
        `Davies-Bouldin = ${s.davies_bouldin} (menor es mejor) · Calinski-Harabasz = ${s.calinski_harabasz}.`;

    grafico('gCodo', {
        type: 'line',
        data: { labels: s.barrido_k.map(b => 'K=' + b.k), datasets: [{ label: 'Inercia', data: s.barrido_k.map(b => b.inercia), borderColor: '#f0a04b', tension: .2 }] },
        options: { plugins: { legend: { display: false } } }
    });

    const tb = $('tablaSegmentos');
    tb.replaceChildren();
    s.segmentos.forEach(x => {
        const tag = el('span', x.nombre, 'etiqueta');
        tag.style.background = colorSeg(x.nombre);
        tb.appendChild(fila([tag, `${x.clientes} (${x.pct_clientes}%)`, x.pct_ingresos + '%', x.recencia_dias,
            x.n_visitas, dinero(x.monto_total), x.intervalo_prom, x.silueta, x.recomendacion]));
    });
}

// ---------------------------------------------------------
// Pestaña: predicción de abandono (clasificación)
// ---------------------------------------------------------
function renderAbandono() {
    const a = datos.abandono, m = a.metricas_test;
    $('defAbandono').textContent =
        `${a.definicion} Se entrenó con ${a.n_train} clientes y se evaluó con ${a.n_test} clientes que el modelo nunca vio ` +
        `(${a.pct_abandono}% de abandono en total). ${a.validacion}`;

    const mb = $('metricasAb');
    mb.replaceChildren();
    [['Exactitud', m.accuracy], ['Precision', m.precision], ['Recall', m.recall], ['F1-Score', m.f1], ['ROC-AUC', m.roc_auc], ['PR-AUC', m.pr_auc]]
        .forEach(([n, v]) => {
            const t = el('div', null, 'tarjeta');
            t.appendChild(el('h3', n)); t.appendChild(el('p', v.toFixed(3)));
            mb.appendChild(t);
        });
    const base = el('div', null, 'tarjeta');
    base.appendChild(el('h3', 'AUC train vs test'));
    base.appendChild(el('p', `${a.auc_train.toFixed(2)} / ${m.roc_auc.toFixed(2)}`));
    base.appendChild(el('small', 'diferencia pequeña = sin sobreajuste fuerte'));
    mb.appendChild(base);

    // matriz de confusión
    const mc = $('matrizConf');
    mc.replaceChildren();
    const [[tn, fp], [fn, tp]] = m.matriz;
    const celda = (n, txt, bueno) => {
        const c = el('div', String(n), 'celda');
        c.style.background = bueno ? '#3fb8af' : '#e0675a';
        c.appendChild(el('small', txt));
        return c;
    };
    mc.appendChild(el('div', '', 'cab'));
    mc.appendChild(el('div', 'Predice: REGRESA', 'cab'));
    mc.appendChild(el('div', 'Predice: ABANDONA', 'cab'));
    mc.appendChild(el('div', 'Real: regresa', 'cab'));
    mc.appendChild(celda(tn, 'verdadero negativo', true));
    mc.appendChild(celda(fp, 'falsa alarma', false));
    mc.appendChild(el('div', 'Real: abandona', 'cab'));
    mc.appendChild(celda(fn, 'abandono no detectado', false));
    mc.appendChild(celda(tp, 'abandono detectado', true));

    grafico('gRoc', {
        type: 'scatter',
        data: {
            datasets: [
                { label: `${a.mejor_modelo} (AUC ${m.roc_auc.toFixed(3)})`, data: a.roc.fpr.map((x, i) => ({ x, y: a.roc.tpr[i] })), showLine: true, borderColor: '#c9a227', backgroundColor: '#c9a227', pointRadius: 0, borderWidth: 2.5 },
                { label: 'Azar (AUC 0.5)', data: [{ x: 0, y: 0 }, { x: 1, y: 1 }], showLine: true, borderColor: '#777', borderDash: [6, 6], pointRadius: 0 }
            ]
        },
        options: { scales: { x: { min: 0, max: 1, title: { display: true, text: 'Tasa de falsos positivos' } }, y: { min: 0, max: 1, title: { display: true, text: 'Tasa de verdaderos positivos (Recall)' } } } }
    });

    grafico('gImp', {
        type: 'bar',
        data: { labels: a.importancias.map(i => i.etiqueta), datasets: [{ label: 'Pérdida de AUC al permutar', data: a.importancias.map(i => i.importancia), backgroundColor: '#3fb8af' }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false } } }
    });

    const tb = $('tablaModelos');
    tb.replaceChildren();
    a.comparacion.forEach(c => {
        const nombre = c.modelo + (c.modelo === a.mejor_modelo ? ' ★' : '');
        tb.appendChild(fila([nombre, Object.entries(c.parametros).map(([k, v]) => `${k}=${v}`).join(', '),
            `${c.cv_auc.toFixed(3)} ± ${c.cv_auc_std.toFixed(3)}`, c.cv_f1.toFixed(3), c.test_auc.toFixed(3)]));
    });
    $('notaModelo').textContent = `★ = modelo elegido por mejor AUC en validación cruzada (no por el conjunto de prueba). ` +
        `Se probaron ${a.comparacion.reduce((s, c) => s + c.combinaciones, 0)} combinaciones de hiperparámetros.`;

    pintarRiesgo(true);
}

function prepararFiltros() {
    const sel = $('filtroSeg');
    const actual = sel.value;
    sel.replaceChildren();
    const todos = el('option', 'Todos'); todos.value = '';
    sel.appendChild(todos);
    datos.segmentacion.segmentos.forEach(s => { const o = el('option', s.nombre); o.value = s.nombre; sel.appendChild(o); });
    sel.value = [...sel.options].some(o => o.value === actual) ? actual : '';
}

function pintarRiesgo(reiniciar) {
    if (reiniciar) mostrados = 25;
    $('valUmbral').textContent = $('umbral').value + '%';
    const lista = listaRiesgo();
    $('conteoRiesgo').textContent =
        `${lista.length} cliente(s) cumplen los filtros. Ordenados de mayor a menor probabilidad de NO volver en ${datos.abandono.horizonte_dias} días.`;
    const tb = $('tablaRiesgo');
    tb.replaceChildren();
    lista.slice(0, mostrados).forEach(c => {
        const celdaRiesgo = el('span');
        const barra = el('span', '', 'barra');
        barra.style.width = Math.round(c.prob * 70) + 'px';
        barra.style.background = c.prob >= .8 ? '#e0675a' : c.prob >= .6 ? '#f0a04b' : '#c9a227';
        celdaRiesgo.appendChild(barra);
        celdaRiesgo.appendChild(document.createTextNode(pct(c.prob, 0)));
        const tag = el('span', c.segmento, 'etiqueta');
        tag.style.background = colorSeg(c.segmento);
        tb.appendChild(fila([c.cliente, c.telefono, celdaRiesgo, c.recencia, c.visitas, tag, c.proxima_estimada, c.servicio_fav]));
    });
    if (!lista.length) tb.appendChild(fila(['Sin clientes con esos filtros.', '', '', '', '', '', '', '']));
    $('btnMas').hidden = lista.length <= mostrados;
}
['umbral', 'filtroSeg', 'filtroTexto', 'ocultarPerdidos'].forEach(id =>
    $(id).addEventListener('input', () => {
        if (!datos) return;
        actualizarKpis();
        if (renderizado.has('tab-abandono')) pintarRiesgo(true);
    }));
$('btnMas').addEventListener('click', () => { mostrados += 25; pintarRiesgo(false); });

// ---------------------------------------------------------
// Pestaña: reglas de asociación
// ---------------------------------------------------------
function renderReglas() {
    const r = datos.reglas;
    $('defReglas').textContent =
        `Algoritmo Apriori sobre ${r.n_canastas} "canastas" (conjunto de servicios distintos que ha usado cada cliente con 2 o más servicios). ` +
        `Soporte mínimo ${pct(r.min_support, 0)}, confianza mínima ${pct(r.min_confianza, 0)}. ` +
        `Cada regla indica qué servicios tienden a pedirse juntos.`;
    const tb = $('tablaReglas');
    tb.replaceChildren();
    if (!r.reglas.length) { tb.appendChild(fila(['No se encontraron reglas con los umbrales actuales.', '', '', '', ''])); return; }
    r.reglas.forEach(x => tb.appendChild(fila([x.si.join(' + '), x.entonces.join(' + '), pct(x.soporte), pct(x.confianza), x.lift.toFixed(2)])));
    grafico('gReglas', {
        type: 'bar',
        data: { labels: r.reglas.map(x => `${x.si.join('+')} → ${x.entonces.join('+')}`), datasets: [{ label: 'Lift', data: r.reglas.map(x => x.lift), backgroundColor: '#c9a227' }] },
        options: { indexAxis: 'y', plugins: { legend: { display: false } }, scales: { y: { ticks: { font: { size: 10 } } } } }
    });
}

// ---------------------------------------------------------
// Pestaña: preparación de datos (ETL)
// ---------------------------------------------------------
function renderEtl() {
    const e = datos.etl;
    const ol = $('pasosEtl');
    ol.replaceChildren();
    e.pasos.forEach(p => ol.appendChild(el('li', p)));
    const tb = $('tablaEtl');
    tb.replaceChildren();
    e.variables.forEach(v => tb.appendChild(fila([v.etiqueta, `${v.nulos} (${v.pct_nulos}%)`, v.outliers_iqr15, v.outliers_iqr30,
        v.media, v.mediana, v.min, v.max, v.tratamiento])));
}

// ---------------------------------------------------------
// Eventos
// ---------------------------------------------------------
$('btnActualizar').addEventListener('click', async () => {
    try { await cargarBasico(); } catch (e) { $('mensajeError').textContent = e.message; $('mensajeError').hidden = false; }
    cargarModelos(false);
});
$('btnReentrenar').addEventListener('click', () => cargarModelos(true));

cargarBasico().catch(e => { $('resumenGeneral').textContent = 'No se pudo cargar el dashboard: ' + e.message; });
cargarModelos(false);
