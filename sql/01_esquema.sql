-- ELEGANT MEN BARBER | MySQL 8 / MariaDB compatible
-- Import this file first. It creates a NEW database and does not delete your old one.
CREATE DATABASE IF NOT EXISTS elegant_men_barber_final CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE elegant_men_barber_final;

CREATE TABLE IF NOT EXISTS clientes (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre VARCHAR(80) NOT NULL,
  apellido VARCHAR(80) NOT NULL,
  telefono VARCHAR(20) NOT NULL,
  correo VARCHAR(150) NULL,
  fecha_registro DATE NOT NULL DEFAULT (CURRENT_DATE),
  activo TINYINT(1) NOT NULL DEFAULT 1,
  creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  actualizado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id), UNIQUE KEY uq_clientes_telefono (telefono),
  UNIQUE KEY uq_clientes_correo (correo), KEY idx_clientes_nombre (apellido,nombre)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS servicios (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre VARCHAR(100) NOT NULL,
  descripcion VARCHAR(255) NULL,
  precio DECIMAL(10,2) NOT NULL,
  duracion_min SMALLINT UNSIGNED NOT NULL DEFAULT 30,
  activo TINYINT(1) NOT NULL DEFAULT 1,
  creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  actualizado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id), UNIQUE KEY uq_servicios_nombre (nombre),
  CONSTRAINT chk_servicios_precio CHECK (precio >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS atenciones (
  id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  cliente_id INT UNSIGNED NOT NULL,
  servicio_id INT UNSIGNED NOT NULL,
  precio DECIMAL(10,2) NOT NULL,
  fecha DATE NOT NULL,
  barbero VARCHAR(100) NOT NULL,
  observaciones VARCHAR(500) NULL,
  creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id), KEY idx_atenciones_cliente_fecha (cliente_id,fecha), KEY idx_atenciones_servicio (servicio_id),
  CONSTRAINT fk_atenciones_cliente FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_atenciones_servicio FOREIGN KEY (servicio_id) REFERENCES servicios(id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_atenciones_precio CHECK (precio >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS auditoria (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  tabla_afectada VARCHAR(64) NOT NULL,
  operacion ENUM('INSERT','UPDATE','DELETE') NOT NULL,
  registro_id BIGINT UNSIGNED NOT NULL,
  fecha_operacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  usuario_bd VARCHAR(150) NOT NULL DEFAULT 'sistema',
  datos_anteriores JSON NULL,
  datos_nuevos JSON NULL,
  PRIMARY KEY (id), KEY idx_auditoria_tabla_fecha (tabla_afectada,fecha_operacion), KEY idx_auditoria_registro (tabla_afectada,registro_id)
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW vista_atenciones AS
SELECT a.id AS id_atencion, a.fecha, c.id AS id_cliente, c.nombre, c.apellido,
       CONCAT(c.nombre,' ',c.apellido) AS cliente, c.telefono,
       s.id AS id_servicio, s.nombre AS servicio, a.precio, a.barbero, a.observaciones
FROM atenciones a
JOIN clientes c ON c.id=a.cliente_id
JOIN servicios s ON s.id=a.servicio_id;

DELIMITER $$
CREATE TRIGGER trg_clientes_ai AFTER INSERT ON clientes FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_nuevos)
 VALUES('clientes','INSERT',NEW.id,CURRENT_USER(),JSON_OBJECT('nombre',NEW.nombre,'apellido',NEW.apellido,'telefono',NEW.telefono,'correo',NEW.correo,'activo',NEW.activo));
END$$
CREATE TRIGGER trg_clientes_au AFTER UPDATE ON clientes FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores,datos_nuevos)
 VALUES('clientes','UPDATE',NEW.id,CURRENT_USER(),JSON_OBJECT('nombre',OLD.nombre,'apellido',OLD.apellido,'telefono',OLD.telefono,'correo',OLD.correo,'activo',OLD.activo),JSON_OBJECT('nombre',NEW.nombre,'apellido',NEW.apellido,'telefono',NEW.telefono,'correo',NEW.correo,'activo',NEW.activo));
END$$
CREATE TRIGGER trg_clientes_ad AFTER DELETE ON clientes FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores)
 VALUES('clientes','DELETE',OLD.id,CURRENT_USER(),JSON_OBJECT('nombre',OLD.nombre,'apellido',OLD.apellido,'telefono',OLD.telefono,'correo',OLD.correo));
END$$
CREATE TRIGGER trg_servicios_ai AFTER INSERT ON servicios FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_nuevos)
 VALUES('servicios','INSERT',NEW.id,CURRENT_USER(),JSON_OBJECT('nombre',NEW.nombre,'descripcion',NEW.descripcion,'precio',NEW.precio,'duracion_min',NEW.duracion_min,'activo',NEW.activo));
END$$
CREATE TRIGGER trg_servicios_au AFTER UPDATE ON servicios FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores,datos_nuevos)
 VALUES('servicios','UPDATE',NEW.id,CURRENT_USER(),JSON_OBJECT('nombre',OLD.nombre,'descripcion',OLD.descripcion,'precio',OLD.precio,'activo',OLD.activo),JSON_OBJECT('nombre',NEW.nombre,'descripcion',NEW.descripcion,'precio',NEW.precio,'activo',NEW.activo));
END$$
CREATE TRIGGER trg_servicios_ad AFTER DELETE ON servicios FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores)
 VALUES('servicios','DELETE',OLD.id,CURRENT_USER(),JSON_OBJECT('nombre',OLD.nombre,'descripcion',OLD.descripcion,'precio',OLD.precio));
END$$
CREATE TRIGGER trg_atenciones_ai AFTER INSERT ON atenciones FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_nuevos)
 VALUES('atenciones','INSERT',NEW.id,CURRENT_USER(),JSON_OBJECT('cliente_id',NEW.cliente_id,'servicio_id',NEW.servicio_id,'precio',NEW.precio,'fecha',NEW.fecha,'barbero',NEW.barbero,'observaciones',NEW.observaciones));
END$$
CREATE TRIGGER trg_atenciones_au AFTER UPDATE ON atenciones FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores,datos_nuevos)
 VALUES('atenciones','UPDATE',NEW.id,CURRENT_USER(),JSON_OBJECT('cliente_id',OLD.cliente_id,'servicio_id',OLD.servicio_id,'precio',OLD.precio,'fecha',OLD.fecha,'barbero',OLD.barbero,'observaciones',OLD.observaciones),JSON_OBJECT('cliente_id',NEW.cliente_id,'servicio_id',NEW.servicio_id,'precio',NEW.precio,'fecha',NEW.fecha,'barbero',NEW.barbero,'observaciones',NEW.observaciones));
END$$
CREATE TRIGGER trg_atenciones_ad AFTER DELETE ON atenciones FOR EACH ROW
BEGIN
 INSERT INTO auditoria(tabla_afectada,operacion,registro_id,usuario_bd,datos_anteriores)
 VALUES('atenciones','DELETE',OLD.id,CURRENT_USER(),JSON_OBJECT('cliente_id',OLD.cliente_id,'servicio_id',OLD.servicio_id,'precio',OLD.precio,'fecha',OLD.fecha,'barbero',OLD.barbero,'observaciones',OLD.observaciones));
END$$
DELIMITER ;
