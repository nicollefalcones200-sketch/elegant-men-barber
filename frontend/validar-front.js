// ======================================
// VALIDACIONES DEL FRONTEND - ELEGANT MEN BARBER
// Se carga DESPUÉS del script de cada página. Revisa el formulario antes
// de enviarlo al servidor y muestra un mensaje claro si hay datos erróneos.
// (El backend repite estas mismas reglas: la validación es doble.)
// ======================================

(function () {
const LETRAS = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$/;
const TELEFONO = /^09\d{8}$/;
const CORREO = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$/;
const PATRON_LETRAS_HTML = "[A-Za-zÁÉÍÓÚÜÑáéíóúüñ' \\-]+";

function hoyLocal() {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

function compactar(t) {
    return String(t ?? '').replace(/\s+/g, ' ').trim();
}

function persona(valor, etiqueta, min, max, errores) {
    const t = compactar(valor);
    if (!t) errores.push(etiqueta + ' es obligatorio');
    else if (t.length < min || t.length > max) errores.push(etiqueta + ' debe tener entre ' + min + ' y ' + max + ' caracteres');
    else if (!LETRAS.test(t)) errores.push(etiqueta + ' solo puede contener letras (sin números ni símbolos)');
}

function erroresCliente(v) {
    const e = [];
    persona(v.nombre, 'El nombre', 2, 80, e);
    persona(v.apellido, 'El apellido', 2, 80, e);
    if (!TELEFONO.test(String(v.telefono || '').replace(/[\s\-]/g, ''))) {
        e.push('El teléfono debe tener 10 dígitos y empezar con 09 (ej. 0991234567)');
    }
    const c = compactar(v.correo);
    if (c && (c.length > 150 || !CORREO.test(c))) e.push('El correo electrónico no tiene un formato válido');
    return e;
}

function erroresServicio(v) {
    const e = [];
    const n = compactar(v.nombre);
    if (n.length < 3 || n.length > 100) e.push('El nombre del servicio debe tener entre 3 y 100 caracteres');
    if (compactar(v.descripcion).length > 255) e.push('La descripción no puede superar 255 caracteres');
    const p = String(v.precio ?? '').trim() === '' ? NaN : Number(v.precio);
    if (!Number.isFinite(p)) e.push('El precio es obligatorio y debe ser un número');
    else if (p < 0.01 || p > 500) e.push('El precio debe estar entre $0.01 y $500.00');
    else if (Math.abs(p * 100 - Math.round(p * 100)) > 1e-6) e.push('El precio admite máximo 2 decimales');
    return e;
}

function erroresAtencion(v) {
    const e = [];
    if (!v.cliente) e.push('Debes seleccionar un cliente');
    if (!v.servicio) e.push('Debes seleccionar un servicio');
    if (!v.fecha) e.push('La fecha es obligatoria');
    else if (v.fecha > hoyLocal()) e.push('La fecha de la atención no puede ser futura');
    else if (v.fecha < '2020-01-01') e.push('La fecha no puede ser anterior a 2020-01-01');
    persona(v.barbero, 'El nombre del barbero', 3, 100, e);
    if (compactar(v.observaciones).length > 500) e.push('Las observaciones no pueden superar 500 caracteres');
    return e;
}

if (typeof document !== 'undefined') {
    const val = id => { const el = document.getElementById(id); return el ? el.value : ''; };
    const atributos = (id, attrs) => {
        const el = document.getElementById(id);
        if (el) for (const k in attrs) el.setAttribute(k, attrs[k]);
    };
    const proteger = (formId, calcular, primerCampo) => {
        const form = document.getElementById(formId);
        if (!form) return false;
        form.setAttribute('novalidate', '');
        form.addEventListener('submit', ev => {
            const errores = calcular();
            if (errores.length) {
                ev.preventDefault();
                ev.stopImmediatePropagation();
                alert('Revisa los datos:\n\n- ' + errores.join('\n- '));
                const campo = document.getElementById(primerCampo);
                if (campo) campo.focus();
            }
        }, true);
        return true;
    };

    // CLIENTES
    if (proteger('formCliente', () => erroresCliente({
        nombre: val('nombre'), apellido: val('apellido'), telefono: val('telefono'), correo: val('correo')
    }), 'nombre')) {
        atributos('nombre', { minlength: 2, maxlength: 80, pattern: PATRON_LETRAS_HTML, title: 'Solo letras' });
        atributos('apellido', { minlength: 2, maxlength: 80, pattern: PATRON_LETRAS_HTML, title: 'Solo letras' });
        atributos('telefono', { maxlength: 10, inputmode: 'numeric', placeholder: '09XXXXXXXX', title: '10 dígitos, empieza con 09' });
        atributos('correo', { maxlength: 150, placeholder: 'ejemplo@correo.com' });
        const tel = document.getElementById('telefono');
        if (tel) {
            const aviso = document.createElement('small');
            aviso.style.cssText = 'color:#ff6b6b;display:none;margin:4px 0 8px;';
            aviso.textContent = 'Solo se permiten números (10 dígitos, empieza con 09)';
            tel.insertAdjacentElement('afterend', aviso);
            let temporizador;
            tel.addEventListener('input', () => {
                if (/\D/.test(tel.value)) {
                    aviso.style.display = 'block';
                    clearTimeout(temporizador);
                    temporizador = setTimeout(() => { aviso.style.display = 'none'; }, 4000);
                }
                tel.value = tel.value.replace(/\D/g, '').slice(0, 10);
            });
        }
    }

    // SERVICIOS
    if (proteger('formularioServicio', () => erroresServicio({
        nombre: val('nombre'), descripcion: val('descripcion'), precio: val('precio')
    }), 'nombre')) {
        atributos('nombre', { minlength: 3, maxlength: 100 });
        atributos('descripcion', { maxlength: 255 });
        atributos('precio', { min: '0.01', max: '500', step: '0.01' });
    }

    // ATENCIONES
    if (proteger('formAtencion', () => erroresAtencion({
        cliente: val('cliente'), servicio: val('servicio'), fecha: val('fecha'),
        barbero: val('barbero'), observaciones: val('observaciones')
    }), 'cliente')) {
        const hoy = hoyLocal();
        atributos('fecha', { max: hoy, min: '2020-01-01' });
        atributos('barbero', { minlength: 3, maxlength: 100, pattern: PATRON_LETRAS_HTML, title: 'Solo letras' });
        atributos('observaciones', { maxlength: 500 });
        // Corrige la fecha por defecto si el otro script la dejó en "mañana" (zona horaria)
        const f = document.getElementById('fecha');
        if (f && (!f.value || f.value > hoy)) f.value = hoy;
    }
}

if (typeof module !== 'undefined') {
    module.exports = { erroresCliente, erroresServicio, erroresAtencion, hoyLocal };
}
})();
