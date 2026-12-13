const express = require('express');
const router = express.Router();
const db = require('../conexion');

// ======================================
// CONSULTAR TODAS LAS ATENCIONES
// ======================================
router.get('/', async (req, res) => {
    try {
        const [atenciones] = await db.query(`
            SELECT * FROM vista_atenciones
            ORDER BY fecha DESC, id_atencion DESC
        `);

        res.json(atenciones);

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: 'Error al consultar atenciones'
        });
    }
});

// ======================================
// CONSULTAR UNA ATENCIÓN
// ======================================
router.get('/:id', async (req, res) => {
    try {
        const [atenciones] = await db.query(
            'SELECT * FROM vista_atenciones WHERE id_atencion = ?',
            [req.params.id]
        );

        if (atenciones.length === 0) {
            return res.status(404).json({
                error: 'Atención no encontrada'
            });
        }

        res.json(atenciones[0]);

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// REGISTRAR ATENCIÓN
// ======================================
router.post('/', async (req, res) => {
    try {
        const {
            cliente_id,
            servicio_id,
            precio,
            fecha,
            barbero,
            observaciones
        } = req.body;

        if (!cliente_id || !servicio_id || !fecha || !barbero) {
            return res.status(400).json({
                error: 'Completa los campos obligatorios'
            });
        }

        const precioNumerico = Number(precio);

        if (!Number.isFinite(precioNumerico) || precioNumerico < 0) {
            return res.status(400).json({
                error: 'El precio debe ser válido y no negativo'
            });
        }

        const [clientes] = await db.query(
            'SELECT id FROM clientes WHERE id = ? AND activo = 1',
            [cliente_id]
        );

        if (clientes.length === 0) {
            return res.status(404).json({
                error: 'Cliente no encontrado o inactivo'
            });
        }

        const [servicios] = await db.query(
            'SELECT id FROM servicios WHERE id = ? AND activo = 1',
            [servicio_id]
        );

        if (servicios.length === 0) {
            return res.status(404).json({
                error: 'Servicio no encontrado o inactivo'
            });
        }

        const [resultado] = await db.query(
            `INSERT INTO atenciones
            (cliente_id, servicio_id, precio, fecha, barbero, observaciones)
            VALUES (?, ?, ?, ?, ?, ?)`,
            [
                cliente_id,
                servicio_id,
                precioNumerico,
                fecha,
                barbero.trim(),
                observaciones || null
            ]
        );

        res.status(201).json({
            mensaje: 'Atención registrada correctamente',
            id: resultado.insertId
        });

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// ACTUALIZAR ATENCIÓN
// ======================================
router.put('/:id', async (req, res) => {
    try {
        const {
            cliente_id,
            servicio_id,
            precio,
            fecha,
            barbero,
            observaciones
        } = req.body;

        if (!cliente_id || !servicio_id || !fecha || !barbero) {
            return res.status(400).json({
                error: 'Completa los campos obligatorios'
            });
        }

        const precioNumerico = Number(precio);

        if (!Number.isFinite(precioNumerico) || precioNumerico < 0) {
            return res.status(400).json({
                error: 'Precio inválido'
            });
        }

        const [resultado] = await db.query(
            `UPDATE atenciones
            SET cliente_id = ?, servicio_id = ?, precio = ?,
                fecha = ?, barbero = ?, observaciones = ?
            WHERE id = ?`,
            [
                cliente_id,
                servicio_id,
                precioNumerico,
                fecha,
                barbero.trim(),
                observaciones || null,
                req.params.id
            ]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Atención no encontrada'
            });
        }

        res.json({
            mensaje: 'Atención actualizada correctamente'
        });

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// ELIMINAR ATENCIÓN
// ======================================
router.delete('/:id', async (req, res) => {
    try {
        const [resultado] = await db.query(
            'DELETE FROM atenciones WHERE id = ?',
            [req.params.id]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Atención no encontrada'
            });
        }

        res.json({
            mensaje: 'Atención eliminada correctamente'
        });

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

module.exports = router;