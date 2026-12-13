const express = require('express');
const router = express.Router();
const db = require('../conexion');

// ======================================
// CONSULTAR CLIENTES ACTIVOS
// ======================================
router.get('/', async (req, res) => {
    
    try {
        const buscar = req.query.buscar || '';

        const [clientes] = await db.query(
            `SELECT * FROM clientes
             WHERE activo = 1
             AND (
                nombre LIKE ?
                OR apellido LIKE ?
                OR telefono LIKE ?
             )
             ORDER BY id DESC`,
            [
                `%${buscar}%`,
                `%${buscar}%`,
                `%${buscar}%`
            ]
        );

        res.json(clientes);

    } catch (error) {
        console.error(error);
        res.status(500).json({
            error: 'Error al consultar clientes'
        });
    }
});

// ======================================
// CONSULTAR UN CLIENTE
// ======================================
router.get('/:id', async (req, res) => {
    try {
        const [clientes] = await db.query(
            'SELECT * FROM clientes WHERE id = ?',
            [req.params.id]
        );

        if (clientes.length === 0) {
            return res.status(404).json({
                error: 'Cliente no encontrado'
            });
        }

        res.json(clientes[0]);

    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

// ======================================
// REGISTRAR CLIENTE
// ======================================
router.post('/', async (req, res) => {
    try {
        const { nombre, apellido, telefono, correo } = req.body;

        if (!nombre || !apellido || !telefono) {
            return res.status(400).json({
                error: 'Nombre, apellido y teléfono son obligatorios'
            });
        }

        const [resultado] = await db.query(
            `INSERT INTO clientes
            (nombre, apellido, telefono, correo)
            VALUES (?, ?, ?, ?)`,
            [
                nombre.trim(),
                apellido.trim(),
                telefono.trim(),
                correo || null
            ]
        );

        res.status(201).json({
            mensaje: 'Cliente registrado correctamente',
            id: resultado.insertId
        });

    } catch (error) {
        if (error.code === 'ER_DUP_ENTRY') {
            return res.status(409).json({
                error: 'El teléfono o correo ya está registrado'
            });
        }

        res.status(500).json({ error: error.message });
    }
});

// ======================================
// ACTUALIZAR CLIENTE
// ======================================
router.put('/:id', async (req, res) => {
    try {
        const { nombre, apellido, telefono, correo } = req.body;

        if (!nombre || !apellido || !telefono) {
            return res.status(400).json({
                error: 'Completa los campos obligatorios'
            });
        }

        const [resultado] = await db.query(
            `UPDATE clientes
            SET nombre = ?, apellido = ?, telefono = ?, correo = ?
            WHERE id = ?`,
            [
                nombre.trim(),
                apellido.trim(),
                telefono.trim(),
                correo || null,
                req.params.id
            ]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Cliente no encontrado'
            });
        }

        res.json({
            mensaje: 'Cliente actualizado correctamente'
        });

    } catch (error) {
        if (error.code === 'ER_DUP_ENTRY') {
            return res.status(409).json({
                error: 'El teléfono o correo ya pertenece a otro cliente'
            });
        }

        res.status(500).json({ error: error.message });
    }
});

// ======================================
// DESACTIVAR CLIENTE
// ======================================
router.delete('/:id', async (req, res) => {
    try {
        const [resultado] = await db.query(
            'UPDATE clientes SET activo = 0 WHERE id = ? AND activo = 1',
            [req.params.id]
        );

        if (resultado.affectedRows === 0) {
            return res.status(404).json({
                error: 'Cliente no encontrado o ya está inactivo'
            });
        }

        res.json({
            mensaje: 'Cliente desactivado correctamente'
        });

    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

module.exports = router;