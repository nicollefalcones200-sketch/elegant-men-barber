const express = require('express');
const router = express.Router();
const db = require('../conexion');

// ======================================
// ESTADÍSTICAS GENERALES
// ======================================
router.get('/', async (req, res) => {
    try {

        const [clientes] = await db.query(`
            SELECT COUNT(*) AS total
            FROM clientes
            WHERE activo = 1
        `);

        const [servicios] = await db.query(`
            SELECT COUNT(*) AS total
            FROM servicios
            WHERE activo = 1
        `);

        const [atenciones] = await db.query(`
            SELECT COUNT(*) AS total
            FROM atenciones
        `);

        const [ingresos] = await db.query(`
            SELECT COALESCE(SUM(precio), 0) AS total
            FROM atenciones
            WHERE fecha = CURDATE()
        `);

        const [ultimasAtenciones] = await db.query(`
            SELECT *
            FROM vista_atenciones
            ORDER BY fecha DESC, id_atencion DESC
            LIMIT 5
        `);

        res.json({
            totalClientes: clientes[0].total,
            totalServicios: servicios[0].total,
            totalAtenciones: atenciones[0].total,
            ingresosHoy: ingresos[0].total,
            ultimasAtenciones
        });

    } catch (error) {
        console.error(error);

        res.status(500).json({
            error: 'Error al cargar el dashboard'
        });
    }
});

module.exports = router;