const express = require('express');
const router = express.Router();

// El análisis de minería de datos corre en Python (carpeta /ml). Node solo reenvía
// la petición al servicio Flask y devuelve su respuesta al dashboard.
const ML_URL = process.env.ML_URL || 'http://127.0.0.1:8000';

async function reenviar(res, ruta, metodo = 'GET') {
    try {
        const r = await fetch(`${ML_URL}${ruta}`, {
            method: metodo,
            signal: AbortSignal.timeout(180000)   // el primer entrenamiento tarda unos segundos
        });
        const texto = await r.text();
        res.status(r.status).type('application/json').send(texto);
    } catch (error) {
        console.error('Servicio de analítica no disponible:', error.message);
        res.status(503).json({
            error: 'El servicio de minería de datos (Python) no está disponible. ' +
                   'Inícialo con: python ml/app.py'
        });
    }
}

// Resultados de los modelos (reentrena solo si la BD cambió)
router.get('/', (req, res) => reenviar(res, '/resumen'));

// Forzar reentrenamiento
router.post('/reentrenar', (req, res) => reenviar(res, '/reentrenar', 'POST'));

module.exports = router;
