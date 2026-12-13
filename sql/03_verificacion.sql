USE elegant_men_barber_final;
SELECT 'clientes' AS tabla, COUNT(*) AS registros FROM clientes
UNION ALL SELECT 'servicios', COUNT(*) FROM servicios
UNION ALL SELECT 'atenciones', COUNT(*) FROM atenciones
UNION ALL SELECT 'auditoria', COUNT(*) FROM auditoria;
SELECT COUNT(*) AS atenciones_sin_cliente FROM atenciones a LEFT JOIN clientes c ON c.id=a.cliente_id WHERE c.id IS NULL;
SELECT COUNT(*) AS atenciones_sin_servicio FROM atenciones a LEFT JOIN servicios s ON s.id=a.servicio_id WHERE s.id IS NULL;
SELECT tabla_afectada, operacion, COUNT(*) AS eventos FROM auditoria GROUP BY tabla_afectada,operacion ORDER BY tabla_afectada,operacion;
SELECT * FROM vista_atenciones ORDER BY fecha DESC LIMIT 20;
