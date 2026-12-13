const express = require('express');
const router = express.Router();

const db = require('../conexion');

// CONSULTAR HISTORIAL DE UN CLIENTE
router.get('/', async (req, res) => {
    try {

        const { cliente_id } = req.query;

        // VALIDAR CLIENTE
        if (!cliente_id || !Number.isInteger(Number(cliente_id))) {
            return res.status(400).json({
                ok: false,
                mensaje: 'Debe seleccionar un cliente válido'
            });
        }

        // CONSULTAR ATENCIONES DEL CLIENTE
        const [resultados] = await db.query(`
            SELECT
                a.id,
                a.fecha,
                s.nombre AS servicio,
                a.barbero,
                a.precio,
                a.observaciones

            FROM atenciones a

            INNER JOIN clientes c
                ON a.cliente_id = c.id

            LEFT JOIN servicios s
                ON a.servicio_id = s.id

            WHERE a.cliente_id = ?

            ORDER BY a.fecha DESC, a.id DESC
        `, [Number(cliente_id)]);

        res.json({
            ok: true,
            total: resultados.length,
            historial: resultados
        });

    } catch (error) {

        console.error('Error al consultar historial:', error);

        res.status(500).json({
            ok: false,
            mensaje: 'Error al consultar el historial',
            error: error.message
        });
    }
});

module.exports = router;