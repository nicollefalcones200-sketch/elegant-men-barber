# Diccionario de datos - Elegant Men Barber

Motor: MySQL 8 / MariaDB (InnoDB, utf8mb4). Base de datos: `elegant_men_barber_final`.

## Modelo relacional

```
clientes (1) ───< atenciones >─── (1) servicios
                      │
        triggers ─────┴──> auditoria  (bitácora de INSERT/UPDATE/DELETE de las 3 tablas)
```
Normalización: 3FN. Cada hecho (atención) referencia a un cliente y un servicio; los datos del cliente y del
catálogo no se repiten. `atenciones.precio` se guarda a propósito (precio histórico cobrado), porque el
catálogo puede cambiar de precio con el tiempo.

## Tabla `clientes`
| Campo | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| id | INT UNSIGNED AI | No | **PK** | Identificador del cliente |
| nombre | VARCHAR(80) | No | – | Nombres (solo letras; validado en backend) |
| apellido | VARCHAR(80) | No | índice (apellido,nombre) | Apellidos |
| telefono | VARCHAR(20) | No | **UNIQUE** | Celular ecuatoriano `09XXXXXXXX` |
| correo | VARCHAR(150) | Sí | **UNIQUE** | Correo electrónico (opcional) |
| fecha_registro | DATE | No | DEFAULT hoy | Fecha de alta del cliente |
| activo | TINYINT(1) | No | DEFAULT 1 | 1 = activo, 0 = inactivo (baja lógica) |
| creado_en / actualizado_en | TIMESTAMP | No | automáticos | Trazabilidad técnica |

## Tabla `servicios`
| Campo | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| id | INT UNSIGNED AI | No | **PK** | Identificador del servicio |
| nombre | VARCHAR(100) | No | **UNIQUE** | Nombre del servicio |
| descripcion | VARCHAR(255) | Sí | – | Detalle del servicio |
| precio | DECIMAL(10,2) | No | **CHECK precio >= 0** | Precio de catálogo (USD) |
| duracion_min | SMALLINT UNSIGNED | No | DEFAULT 30 | Duración estimada en minutos |
| activo | TINYINT(1) | No | DEFAULT 1 | Disponible para nuevas atenciones |

## Tabla `atenciones` (transacciones)
| Campo | Tipo | Nulo | Restricción | Descripción |
|---|---|---|---|---|
| id | INT UNSIGNED AI | No | **PK** | Identificador de la atención |
| cliente_id | INT UNSIGNED | No | **FK → clientes.id** (RESTRICT / CASCADE) | Cliente atendido |
| servicio_id | INT UNSIGNED | No | **FK → servicios.id** (RESTRICT / CASCADE) | Servicio realizado |
| precio | DECIMAL(10,2) | No | **CHECK precio >= 0** | Precio cobrado (en altas se toma del catálogo) |
| fecha | DATE | No | índice (cliente_id,fecha); validado: no futura y ≥ fecha_registro | Fecha de la atención |
| barbero | VARCHAR(100) | No | – | Barbero que atendió |
| observaciones | VARCHAR(500) | Sí | – | Nota libre |
| creado_en | TIMESTAMP | No | automático | Fecha técnica de captura |

## Tabla `auditoria`
Bitácora automática (triggers AFTER INSERT/UPDATE/DELETE en las tres tablas): `tabla_afectada`, `operacion`
(ENUM), `registro_id`, `fecha_operacion`, `usuario_bd`, `datos_anteriores` (JSON), `datos_nuevos` (JSON).
Además el servicio de minería la usa como **huella** para saber si debe reentrenar los modelos.

## Vista `vista_atenciones`
Une atenciones + clientes + servicios para consultas del sistema y del dashboard.

## Reglas de integridad aplicadas (BD + backend)
- Llaves foráneas con `ON DELETE RESTRICT`: no se puede borrar un cliente/servicio con atenciones.
- `UNIQUE` en teléfono, correo y nombre de servicio; `CHECK` de precios no negativos.
- Backend (`validaciones.js`): formato de teléfono/correo, rango de precio ($0.01-$500), fecha real, no futura,
  no anterior al registro del cliente, cliente/servicio activos, precio tomado del catálogo.
- Auditoría de calidad: `sql/04_auditoria_calidad.sql` (nulos, duplicados, huérfanos, rangos) - todo en 0.

## Variables derivadas para minería de datos (una fila por cliente, calculadas en `ml/pipeline.py`)
| Variable | Cálculo | Uso |
|---|---|---|
| n_visitas | nº de atenciones | Frecuencia (F) |
| recencia_dias | días desde la última visita hasta la fecha de referencia | Recencia (R) |
| monto_total | suma de precios | Monetario (M) |
| ticket_prom | monto_total / n_visitas | Clasificador |
| intervalo_prom / intervalo_std | media y desv. de días entre visitas consecutivas | Ritmo del cliente |
| antiguedad_dias | días desde fecha_registro | Clasificador |
| visitas_90d | visitas en los últimos 90 días | Clasificador |
| servicios_distintos | nº de servicios diferentes usados | Clasificador |
| frecuencia_mensual | n_visitas / meses de antigüedad | Clasificador |
| atraso_relativo | recencia_dias / intervalo_prom | Cuánto se atrasó vs. su ritmo |
| sin_intervalo | 1 si tiene < 2 visitas | Bandera de imputación |
| servicio_fav, barbero_fav | moda (One-Hot) | Clasificador |
| **abandono** (etiqueta) | 1 si no hay atención en los 60 días posteriores al corte | Variable objetivo |
