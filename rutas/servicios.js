const express = require('express');
const router = express.Router();
const db = require('../conexion');

// ======================================
// CONSULTAR TODOS LOS SERVICIOS
// ======================================
router.get('/', async (req, res) => {
    try {
        const [servicios] = await db.query(
            'SELECT * FROM servicios ORDER BY id DESC'
        );

        res.json(servicios);

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: 'Error al consultar servicios'
        });
    }
});

// ======================================
// CONSULTAR UN SERVICIO
// ======================================
router.get('/:id', async (req, res) => {
    try {
        const [servicios] = await db.query(
            'SELECT * FROM servicios WHERE id = ?',
            [req.params.id]
        );

        if (servicios.length === 0) {
            return res.status(404).json({
                error: 'Servicio no encontrado'
            });
        }

        res.json(servicios[0]);

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// REGISTRAR SERVICIO
// ======================================
router.post('/', async (req, res) => {
    try {
        const {
            nombre,
            descripcion,
            precio,
            duracion_min
        } = req.body;

        if (!nombre || precio === undefined || precio === '') {
            return res.status(400).json({
                error: 'El nombre y el precio son obligatorios'
            });
        }

        const precioNumerico = Number(precio);
        const duracion = Number(duracion_min || 30);

        if (!Number.isFinite(precioNumerico) || precioNumerico < 0) {
            return res.status(400).json({
                error: 'El precio debe ser un número válido y no negativo'
            });
        }

        if (!Number.isInteger(duracion) || duracion <= 0) {
            return res.status(400).json({
                error: 'La duración debe ser un número entero positivo'
            });
        }

        const [resultado] = await db.query(
            `INSERT INTO servicios
            (nombre, descripcion, precio, duracion_min)
            VALUES (?, ?, ?, ?)`,
            [
                nombre.trim(),
                descripcion || null,
                precioNumerico,
                duracion
            ]
        );

        res.status(201).json({
            mensaje: 'Servicio registrado correctamente',
            id: resultado.insertId
        });

    } catch (error) {
        console.error(error);

        if (error.code === 'ER_DUP_ENTRY') {
            return res.status(409).json({
                error: 'Ya existe un servicio con ese nombre'
            });
        }

        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// ACTUALIZAR SERVICIO
// ======================================
router.put('/:id', async (req, res) => {
    try {
        const {
            nombre,
            descripcion,
            precio,
            duracion_min
        } = req.body;

        if (!nombre || precio === undefined || precio === '') {
            return res.status(400).json({
                error: 'El nombre y el precio son obligatorios'
            });
        }

        const precioNumerico = Number(precio);
        const duracion = Number(duracion_min || 30);

        if (!Number.isFinite(precioNumerico) || precioNumerico < 0) {
            return res.status(400).json({
                error: 'Precio inválido'
            });
        }

        if (!Number.isInteger(duracion) || duracion <= 0) {
            return res.status(400).json({
                error: 'Duración inválida'
            });
        }

        const [resultado] = await db.query(
            `UPDATE servicios
            SET nombre = ?, descripcion = ?, precio = ?, duracion_min = ?
            WHERE id = ?`,
            [
                nombre.trim(),
                descripcion || null,
                precioNumerico,
                duracion,
                req.params.id
            ]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Servicio no encontrado'
            });
        }

        res.json({
            mensaje: 'Servicio actualizado correctamente'
        });

    } catch (error) {
        console.error(error);

        if (error.code === 'ER_DUP_ENTRY') {
            return res.status(409).json({
                error: 'Ya existe otro servicio con ese nombre'
            });
        }

        res.status(500).json({
            error: error.message
        });
    }
});

// ======================================
// DESACTIVAR SERVICIO
// ======================================
router.delete('/:id', async (req, res) => {
    try {
        const [resultado] = await db.query(
            'UPDATE servicios SET activo = 0 WHERE id = ? AND activo = 1',
            [req.params.id]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Servicio no encontrado o ya está inactivo'
            });
        }

        res.json({
            mensaje: 'Servicio desactivado correctamente'
        });

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: error.message
        });
    }
});

module.exports = router;