-- =====================================================================
-- 04_auditoria_calidad.sql
-- Auditoría de calidad de datos - Elegant Men Barber (MySQL)
-- Verifica que el repositorio está listo para la fase de preparación
-- y modelado (CRISP-DM). Ejecutar en phpMyAdmin > pestaña SQL.
-- =====================================================================
USE elegant_men_barber_final;

-- ---------------------------------------------------------------------
-- 1. CONTEO DE REGISTROS POR TABLA
-- ---------------------------------------------------------------------
SELECT 'clientes'   AS tabla, COUNT(*) AS total FROM clientes
UNION ALL SELECT 'servicios',  COUNT(*) FROM servicios
UNION ALL SELECT 'atenciones', COUNT(*) FROM atenciones
UNION ALL SELECT 'auditoria',  COUNT(*) FROM auditoria;

-- ---------------------------------------------------------------------
-- 2. VALORES NULOS O VACÍOS EN CAMPOS CLAVE
-- ---------------------------------------------------------------------
SELECT
    SUM(nombre   IS NULL OR TRIM(nombre)   = '') AS clientes_nombre_vacio,
    SUM(apellido IS NULL OR TRIM(apellido) = '') AS clientes_apellido_vacio,
    SUM(telefono IS NULL OR TRIM(telefono) = '') AS clientes_telefono_vacio,
    SUM(correo   IS NULL)                        AS clientes_correo_nulo_opcional
FROM clientes;

SELECT
    SUM(precio  IS NULL)                         AS atenciones_precio_nulo,
    SUM(fecha   IS NULL)                         AS atenciones_fecha_nula,
    SUM(barbero IS NULL OR TRIM(barbero) = '')   AS atenciones_barbero_vacio,
    SUM(observaciones IS NULL)                   AS atenciones_observ_nulo_opcional
FROM atenciones;

-- ---------------------------------------------------------------------
-- 3. DUPLICADOS
-- (cada consulta debe devolver 0 filas)
-- ---------------------------------------------------------------------
SELECT telefono, COUNT(*) AS veces FROM clientes
GROUP BY telefono HAVING COUNT(*) > 1;

SELECT correo, COUNT(*) AS veces FROM clientes
WHERE correo IS NOT NULL GROUP BY correo HAVING COUNT(*) > 1;

SELECT nombre, apellido, COUNT(*) AS veces FROM clientes
GROUP BY nombre, apellido HAVING COUNT(*) > 1;

SELECT nombre, COUNT(*) AS veces FROM servicios
GROUP BY nombre HAVING COUNT(*) > 1;

-- ---------------------------------------------------------------------
-- 4. INTEGRIDAD REFERENCIAL (registros huérfanos; deben dar 0)
-- ---------------------------------------------------------------------
SELECT COUNT(*) AS atenciones_sin_cliente
FROM atenciones a LEFT JOIN clientes c ON c.id = a.cliente_id
WHERE c.id IS NULL;

SELECT COUNT(*) AS atenciones_sin_servicio
FROM atenciones a LEFT JOIN servicios s ON s.id = a.servicio_id
WHERE s.id IS NULL;

-- ---------------------------------------------------------------------
-- 5. RANGOS VÁLIDOS
-- ---------------------------------------------------------------------
-- 5.1 Precios de atenciones: mínimo, máximo, promedio y valores no válidos
SELECT MIN(precio) AS precio_min, MAX(precio) AS precio_max,
       ROUND(AVG(precio), 2) AS precio_promedio,
       SUM(precio <= 0) AS precios_cero_o_negativos
FROM atenciones;

-- 5.2 Precio cobrado distinto al del catálogo (debe dar 0)
SELECT COUNT(*) AS precio_distinto_catalogo
FROM atenciones a JOIN servicios s ON s.id = a.servicio_id
WHERE a.precio <> s.precio;

-- 5.3 Rango de fechas y fechas futuras (futuras debe dar 0)
SELECT MIN(fecha) AS fecha_min, MAX(fecha) AS fecha_max,
       SUM(fecha > CURDATE()) AS fechas_futuras
FROM atenciones;

-- 5.4 Atenciones anteriores al registro del cliente (inconsistencia lógica)
SELECT COUNT(*) AS atenciones_antes_del_registro
FROM atenciones a JOIN clientes c ON c.id = a.cliente_id
WHERE a.fecha < c.fecha_registro;

-- 5.5 Formato de teléfono y correo (deben dar 0 si todo es válido)
SELECT COUNT(*) AS telefonos_formato_invalido
FROM clientes WHERE telefono NOT REGEXP '^09[0-9]{8}$';

SELECT COUNT(*) AS correos_formato_invalido
FROM clientes
WHERE correo IS NOT NULL
  AND correo NOT REGEXP '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$';

-- ---------------------------------------------------------------------
-- 6. CONSISTENCIA DEL NEGOCIO
-- ---------------------------------------------------------------------
SELECT activo, COUNT(*) AS clientes FROM clientes GROUP BY activo;

SELECT COUNT(*) AS clientes_sin_atenciones
FROM clientes c
WHERE NOT EXISTS (SELECT 1 FROM atenciones a WHERE a.cliente_id = c.id);

SELECT barbero, COUNT(*) AS atenciones, ROUND(SUM(precio), 2) AS ingresos
FROM atenciones GROUP BY barbero ORDER BY atenciones DESC;

SELECT s.nombre, COUNT(a.id) AS atenciones, ROUND(SUM(a.precio), 2) AS ingresos
FROM servicios s LEFT JOIN atenciones a ON a.servicio_id = s.id
GROUP BY s.id, s.nombre ORDER BY atenciones DESC;

-- ---------------------------------------------------------------------
-- 7. BITÁCORA DE AUDITORÍA (trazabilidad de los cambios)
-- ---------------------------------------------------------------------
SELECT tabla_afectada, operacion, COUNT(*) AS eventos
FROM auditoria GROUP BY tabla_afectada, operacion
ORDER BY tabla_afectada, operacion;
