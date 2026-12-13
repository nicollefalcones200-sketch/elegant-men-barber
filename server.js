const express = require('express');
const cors = require('cors');
const path = require('path');

require('dotenv').config({
    path: path.join(__dirname, '.env')
});

const app = express();

// CONFIGURACIONES
app.use(cors());
app.use(express.json());

// ARCHIVOS FRONTEND
app.use(express.static(path.join(__dirname, 'frontend')));
const { validarPeticion } = require('./validaciones');
const dbValidacion = require('./conexion');
app.use('/api/clientes', validarPeticion('clientes'));
app.use('/api/servicios', validarPeticion('servicios'));
app.use('/api/atenciones', validarPeticion('atenciones', dbValidacion));



// RUTAS API
app.use('/api/clientes', require('./rutas/clientes'));
app.use('/api/servicios', require('./rutas/servicios'));
app.use('/api/atenciones', require('./rutas/atenciones'));
app.use('/api/historial', require('./rutas/historial'));
app.use('/api/dashboard', require('./rutas/dashboard'));
app.use('/api/analitica', require('./rutas/analitica'));

// COMPROBAR CONEXIÓN CON MYSQL
app.get('/api/health', async (req, res) => {
    try {
        const db = require('./conexion');

        await db.query('SELECT 1');

        res.json({
            ok: true,
            database: process.env.DB_NAME || 'elegant_men_barber_final'
        });

    } catch (error) {
        console.error(error);

        res.status(500).json({
            ok: false,
            error: error.message
        });
    }
});

// PÁGINA PRINCIPAL
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, 'frontend', 'index.html'));
});

// INICIAR SERVIDOR
const PORT = Number(process.env.PORT || 5000);

app.listen(PORT, () => {
    console.log('================================');
    console.log('ELEGANT MEN BARBER');
    console.log('Servidor iniciado correctamente');
    console.log(`http://localhost:${PORT}`);
    console.log('================================');
});