const selectorCliente = document.getElementById('buscarCliente');
const botonBuscar = document.getElementById('btnBuscar');
const tablaHistorial = document.getElementById('tablaHistorial');
const nombreCliente = document.getElementById('nombreCliente');
const mensaje = document.getElementById('mensaje');

let clientesCargados = [];

// ======================================
// CARGAR CLIENTES
// ======================================

async function cargarClientes() {
    try {
        const respuesta = await fetch('/api/clientes');

        if (!respuesta.ok) {
            throw new Error('No se pudieron consultar los clientes');
        }

        clientesCargados = await respuesta.json();

        selectorCliente.innerHTML =
            '<option value="">Seleccione un cliente</option>';

        clientesCargados.forEach(cliente => {

            const opcion = document.createElement('option');

            opcion.value = cliente.id;
            opcion.textContent =
                cliente.nombre + ' ' + cliente.apellido;

            selectorCliente.appendChild(opcion);
        });

    } catch (error) {
        console.error(error);
        mensaje.textContent = 'Error al cargar los clientes.';
    }
}

// ======================================
// CONSULTAR HISTORIAL
// ======================================

botonBuscar.addEventListener('click', async () => {

    const id = selectorCliente.value;

    if (!id) {
        alert('Seleccione un cliente.');
        return;
    }

    try {

        botonBuscar.disabled = true;
        botonBuscar.textContent = 'Consultando...';

        tablaHistorial.replaceChildren();
        mensaje.textContent = '';

        const cliente = clientesCargados.find(
            c => String(c.id) === String(id)
        );

        if (cliente) {
            nombreCliente.textContent =
                'Cliente: ' + cliente.nombre + ' ' +
                cliente.apellido +
                ' | Teléfono: ' + cliente.telefono;
        }

        // CONSULTAR HISTORIAL EN EL BACKEND

        const respuesta = await fetch(
            `/api/historial?cliente_id=${encodeURIComponent(id)}`
        );

        const data = await respuesta.json();

        if (!respuesta.ok || !data.ok) {
            throw new Error(data.mensaje || data.error ||
                'Error al consultar el historial');
        }

        const historial = data.historial;

        // MOSTRAR TOTAL DE ATENCIONES

        mensaje.textContent =
            'Total de atenciones: ' + data.total;

        // COMPROBAR SI EXISTEN ATENCIONES

        if (historial.length === 0) {

            tablaHistorial.innerHTML = `
                <tr>
                    <td colspan="5">
                        Este cliente todavía no tiene atenciones.
                    </td>
                </tr>
            `;

            return;
        }

        // MOSTRAR RESULTADOS

        historial.forEach(atencion => {

            const fila = document.createElement('tr');

            const valores = [
                atencion.fecha,
                atencion.servicio || 'Servicio no disponible',
                atencion.barbero || 'No registrado',
                '$' + Number(atencion.precio).toFixed(2),
                atencion.observaciones || 'Sin observaciones'
            ];

            valores.forEach(valor => {

                const celda = document.createElement('td');

                celda.textContent = valor;

                fila.appendChild(celda);
            });

            tablaHistorial.appendChild(fila);
        });

    } catch (error) {

        console.error('Error:', error);

        mensaje.textContent = error.message;

    } finally {

        botonBuscar.disabled = false;
        botonBuscar.textContent = 'Consultar historial';
    }
});

// ======================================
// INICIAR
// ======================================

cargarClientes();