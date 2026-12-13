// ======================================
// VALIDACIONES DEL BACKEND - ELEGANT MEN BARBER
// Reglas centralizadas: se usan en clientes, servicios y atenciones.
// Cada función devuelve { errores: [], datos: {} }. Si errores tiene
// elementos, la ruta responde 400 y NO toca la base de datos.
// ======================================

const SOLO_LETRAS = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$/;
const TELEFONO_EC = /^09\d{8}$/;
const CORREO = /^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$/;
const FECHA = /^\d{4}-\d{2}-\d{2}$/;

const PRECIO_MIN = 0.01;
const PRECIO_MAX = 500;
const FECHA_MINIMA = '2020-01-01';

function limpiar(valor) {
    return typeof valor === 'string' ? valor.replace(/\s+/g, ' ').trim() : '';
}

function capitalizar(texto) {
    return texto
        .toLowerCase()
        .replace(/(^|[ '\-])([a-záéíóúüñ])/g, (m, sep, letra) => sep + letra.toUpperCase());
}

function hoyLocal() {
    const d = new Date();
    const mes = String(d.getMonth() + 1).padStart(2, '0');
    const dia = String(d.getDate()).padStart(2, '0');
    return `${d.getFullYear()}-${mes}-${dia}`;
}

function fechaReal(texto) {
    if (!FECHA.test(texto)) return false;
    const [a, m, d] = texto.split('-').map(Number);
    const f = new Date(Date.UTC(a, m - 1, d));
    return f.getUTCFullYear() === a && f.getUTCMonth() === m - 1 && f.getUTCDate() === d;
}

function enteroPositivo(valor) {
    const n = Number(valor);
    return (typeof valor === 'number' || (typeof valor === 'string' && valor.trim() !== ''))
        && Number.isInteger(n) && n > 0 ? n : null;
}

function validarNombrePersona(valor, etiqueta, errores, min = 2, max = 80) {
    if (typeof valor !== 'string') {
        errores.push(`${etiqueta} debe ser texto`);
        return '';
    }
    const texto = limpiar(valor);
    if (!texto) {
        errores.push(`${etiqueta} es obligatorio`);
    } else if (texto.length < min || texto.length > max) {
        errores.push(`${etiqueta} debe tener entre ${min} y ${max} caracteres`);
    } else if (!SOLO_LETRAS.test(texto)) {
        errores.push(`${etiqueta} solo puede contener letras, espacios, apóstrofes y guiones`);
    }
    return capitalizar(texto);
}

// ---------- CLIENTES ----------
function validarCliente(body = {}) {
    const errores = [];
    const nombre = validarNombrePersona(body.nombre, 'El nombre', errores);
    const apellido = validarNombrePersona(body.apellido, 'El apellido', errores);

    let telefono = '';
    if (typeof body.telefono !== 'string') {
        errores.push('El teléfono es obligatorio y debe enviarse como texto');
    } else {
        telefono = body.telefono.replace(/[\s\-]/g, '');
        if (!TELEFONO_EC.test(telefono)) {
            errores.push('El teléfono debe tener 10 dígitos y empezar con 09 (ej. 0991234567)');
        }
    }

    let correo = null;
    if (body.correo !== undefined && body.correo !== null && body.correo !== '') {
        if (typeof body.correo !== 'string') {
            errores.push('El correo debe ser texto');
        } else {
            const c = body.correo.trim().toLowerCase();
            if (c.length > 150) {
                errores.push('El correo no puede superar 150 caracteres');
            } else if (!CORREO.test(c)) {
                errores.push('El correo electrónico no tiene un formato válido');
            } else {
                correo = c;
            }
        }
    }

    return { errores, datos: { nombre, apellido, telefono, correo } };
}

// ---------- SERVICIOS ----------
function validarServicio(body = {}) {
    const errores = [];

    let nombre = '';
    if (typeof body.nombre !== 'string') {
        errores.push('El nombre del servicio es obligatorio y debe ser texto');
    } else {
        nombre = limpiar(body.nombre);
        if (nombre.length < 3 || nombre.length > 100) {
            errores.push('El nombre del servicio debe tener entre 3 y 100 caracteres');
        }
    }

    let descripcion = null;
    if (body.descripcion !== undefined && body.descripcion !== null && body.descripcion !== '') {
        if (typeof body.descripcion !== 'string') {
            errores.push('La descripción debe ser texto');
        } else {
            const d = limpiar(body.descripcion);
            if (d.length > 255) {
                errores.push('La descripción no puede superar 255 caracteres');
            } else {
                descripcion = d || null;
            }
        }
    }

    let precio = null;
    const crudo = body.precio;
    const numero = typeof crudo === 'number' || (typeof crudo === 'string' && crudo.trim() !== '')
        ? Number(crudo) : NaN;
    if (!Number.isFinite(numero)) {
        errores.push('El precio es obligatorio y debe ser un número');
    } else if (numero < PRECIO_MIN || numero > PRECIO_MAX) {
        errores.push(`El precio debe estar entre $${PRECIO_MIN.toFixed(2)} y $${PRECIO_MAX.toFixed(2)}`);
    } else if (Math.abs(numero * 100 - Math.round(numero * 100)) > 1e-6) {
        errores.push('El precio admite máximo 2 decimales');
    } else {
        precio = Math.round(numero * 100) / 100;
    }

    let duracion_min = 30;
    if (body.duracion_min !== undefined && body.duracion_min !== null && body.duracion_min !== '') {
        const d = enteroPositivo(body.duracion_min);
        if (d === null || d < 5 || d > 480) {
            errores.push('La duración debe ser un número entero entre 5 y 480 minutos');
        } else {
            duracion_min = d;
        }
    }

    return { errores, datos: { nombre, descripcion, precio, duracion_min } };
}

// ---------- ATENCIONES ----------
// En POST el precio se toma del catálogo de servicios (no se confía en el navegador).
// En PUT (validarPrecio = true) se valida el precio enviado.
function validarAtencion(body = {}, { validarPrecio = false } = {}) {
    const errores = [];

    const cliente_id = enteroPositivo(body.cliente_id);
    if (cliente_id === null) errores.push('Debes seleccionar un cliente válido');

    const servicio_id = enteroPositivo(body.servicio_id);
    if (servicio_id === null) errores.push('Debes seleccionar un servicio válido');

    let fecha = '';
    if (typeof body.fecha !== 'string' || !body.fecha) {
        errores.push('La fecha es obligatoria');
    } else if (!fechaReal(body.fecha)) {
        errores.push('La fecha no es válida (formato AAAA-MM-DD)');
    } else if (body.fecha > hoyLocal()) {
        errores.push('La fecha de la atención no puede ser futura');
    } else if (body.fecha < FECHA_MINIMA) {
        errores.push(`La fecha no puede ser anterior a ${FECHA_MINIMA}`);
    } else {
        fecha = body.fecha;
    }

    const barbero = validarNombrePersona(body.barbero, 'El nombre del barbero', errores, 3, 100);

    let observaciones = null;
    if (body.observaciones !== undefined && body.observaciones !== null && body.observaciones !== '') {
        if (typeof body.observaciones !== 'string') {
            errores.push('Las observaciones deben ser texto');
        } else {
            const o = limpiar(body.observaciones);
            if (o.length > 500) {
                errores.push('Las observaciones no pueden superar 500 caracteres');
            } else {
                observaciones = o || null;
            }
        }
    }

    let precio = null;
    if (validarPrecio) {
        const numero = typeof body.precio === 'number' || (typeof body.precio === 'string' && body.precio.trim() !== '')
            ? Number(body.precio) : NaN;
        if (!Number.isFinite(numero) || numero < PRECIO_MIN || numero > PRECIO_MAX) {
            errores.push(`El precio debe ser un número entre $${PRECIO_MIN.toFixed(2)} y $${PRECIO_MAX.toFixed(2)}`);
        } else {
            precio = Math.round(numero * 100) / 100;
        }
    }

    return { errores, datos: { cliente_id, servicio_id, fecha, barbero, observaciones, precio } };
}

function idValido(valor) {
    return enteroPositivo(valor) !== null;
}

function mensajeDuplicado(error, entidad) {
    const detalle = String(error.sqlMessage || '');
    if (entidad === 'cliente') {
        if (detalle.includes('telefono')) return 'Ya existe un cliente con ese teléfono';
        if (detalle.includes('correo')) return 'Ya existe un cliente con ese correo electrónico';
        return 'El teléfono o el correo ya están registrados';
    }
    return 'Ya existe un servicio con ese nombre';
}

// ======================================
// MIDDLEWARE: se ejecuta ANTES de las rutas en POST y PUT.
// Si hay errores responde 400 y la petición no llega a la base de datos.
// Si todo está bien, reemplaza req.body por los datos ya limpios
// (espacios recortados, nombres con mayúscula inicial, correo en minúscula).
// ======================================
function responder400(res, errores) {
    return res.status(400).json({ error: errores.join('. ') });
}

function validarPeticion(tipo, db = null) {
    return async (req, res, next) => {
        try {
            const metodo = req.method;
            const id = req.path.replace(/^\//, '');

            if ((metodo === 'PUT' || metodo === 'DELETE') && id && !idValido(id)) {
                return responder400(res, ['El identificador del registro no es válido']);
            }
            if (metodo !== 'POST' && metodo !== 'PUT') return next();

            const body = req.body && typeof req.body === 'object' ? req.body : {};

            if (tipo === 'clientes') {
                const { errores, datos } = validarCliente(body);
                if (errores.length) return responder400(res, errores);
                req.body = datos;
                return next();
            }

            if (tipo === 'servicios') {
                const { errores, datos } = validarServicio(body);
                if (errores.length) return responder400(res, errores);
                req.body = datos;
                return next();
            }

            if (tipo === 'atenciones') {
                const { errores, datos } = validarAtencion(body, { validarPrecio: metodo === 'PUT' });
                if (errores.length) return responder400(res, errores);

                const esNueva = metodo === 'POST';
                const [clientes] = await db.query(
                    esNueva
                        ? 'SELECT id, fecha_registro FROM clientes WHERE id = ? AND activo = 1'
                        : 'SELECT id, fecha_registro FROM clientes WHERE id = ?',
                    [datos.cliente_id]
                );
                if (!clientes.length) {
                    return responder400(res, ['El cliente seleccionado no existe o está inactivo']);
                }

                const [servicios] = await db.query(
                    esNueva
                        ? 'SELECT id, precio FROM servicios WHERE id = ? AND activo = 1'
                        : 'SELECT id, precio FROM servicios WHERE id = ?',
                    [datos.servicio_id]
                );
                if (!servicios.length) {
                    return responder400(res, ['El servicio seleccionado no existe o está inactivo']);
                }

                const registro = String(clientes[0].fecha_registro).slice(0, 10);
                if (datos.fecha < registro) {
                    return responder400(res, [`La fecha de la atención no puede ser anterior al registro del cliente (${registro})`]);
                }

                if (esNueva) datos.precio = Number(servicios[0].precio);
                req.body = datos;
                return next();
            }

            return next();
        } catch (error) {
            console.error(error);
            return res.status(500).json({ error: 'Error al validar los datos' });
        }
    };
}

module.exports = {
    validarCliente,
    validarServicio,
    validarAtencion,
    validarPeticion,
    idValido,
    mensajeDuplicado,
    hoyLocal
};
