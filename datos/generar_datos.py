#!/usr/bin/env python3
"""
Generador de datos simulados realistas - Elegant Men Barber
===========================================================
Regenera sql/02_datos.sql con un comportamiento de clientes verosímil
(semilla fija => resultado reproducible).

Por qué existe: un reparto "round-robin" (cada barbero con exactamente 200
atenciones, servicios rotando en orden) no contiene patrones que la minería
pueda descubrir. Aquí cada cliente tiene un perfil latente:

  * frecuencia de visita propia (VIP cada ~9 días ... ocasional cada ~75 días)
  * probabilidad de abandono (deja de venir en una fecha aleatoria)
  * afinidad por un grupo de servicios (barba / moderno / premium / familiar)
  * barbero preferido (70 % de fidelidad)

Cumple las restricciones del esquema y de 04_auditoria_calidad.sql:
precio = precio de catálogo, fecha >= fecha_registro, sin fechas futuras,
teléfonos/correos únicos, sin pares nombre+apellido repetidos.

Uso:   python datos/generar_datos.py
"""
import math
import os
import random
from datetime import date, timedelta

SEMILLA = 42
N_CLIENTES = 600
FECHA_INICIO = date(2025, 1, 1)
FECHA_FIN = date(2026, 12, 10)          # última fecha con datos (no futura)
SALIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sql', '02_datos.sql')

NOMBRES = ['José', 'Carlos', 'Andrés', 'Daniel', 'Luis', 'Miguel', 'Javier', 'Fernando', 'David',
           'Diego', 'Alejandro', 'Gabriel', 'Mateo', 'Sebastián', 'Nicolás', 'Kevin', 'Bryan',
           'Jonathan', 'Ángel', 'Cristian', 'Marco', 'Pablo', 'Ricardo', 'Eduardo', 'Esteban',
           'Adrián', 'Santiago', 'Emilio', 'Jorge', 'Pedro', 'Manuel', 'Francisco', 'Roberto',
           'Henry', 'Josué', 'Anthony', 'Steven', 'Wilson', 'Byron', 'Washington']
APELLIDOS = ['Zambrano', 'López', 'Molina', 'Mera', 'Rivas', 'Cevallos', 'Cedeño', 'Rodríguez',
             'Alcívar', 'Quijije', 'Navarrete', 'Burgos', 'Vera', 'Castro', 'González', 'Santana',
             'Cárdenas', 'Salazar', 'Ponce', 'Bravo', 'Intriago', 'Vélez', 'Cabrera', 'Mendoza',
             'García', 'Delgado', 'Loor', 'Solórzano', 'Pazmiño', 'Moreira', 'Pérez', 'Reyes',
             'Párraga', 'Macías', 'Zamora', 'Chávez', 'Anchundia', 'Barreiro', 'Mieles', 'Pincay',
             'Muñoz', 'Álava', 'Giler', 'Palma', 'Tuárez', 'Zevallos', 'Villamar', 'Basurto']

SERVICIOS = [  # (nombre, descripcion, precio, duracion)
    ('Corte clásico', 'Corte tradicional con tijera y máquina', 5.00, 30),
    ('Degradado (fade)', 'Degradado bajo, medio o alto', 6.00, 40),
    ('Taper fade', 'Degradado suave en patillas y nuca', 6.50, 40),
    ('Corte con diseño', 'Corte con líneas o figuras', 8.00, 50),
    ('Corte + barba', 'Corte y perfilado de barba', 8.50, 55),
    ('Arreglo de barba', 'Perfilado y arreglo de barba', 4.00, 25),
    ('Afeitado clásico', 'Afeitado tradicional con toalla caliente', 5.00, 30),
    ('Corte infantil', 'Corte para niños', 4.50, 30),
    ('Lavado de cabello', 'Lavado y acondicionamiento', 3.00, 15),
    ('Corte + lavado', 'Corte de cabello y lavado', 7.00, 45),
    ('Pigmentación de barba', 'Aplicación cosmética para definir barba', 7.50, 35),
    ('Combo premium', 'Corte, barba y lavado', 12.00, 75),
]
IDX = {s[0]: i + 1 for i, s in enumerate(SERVICIOS)}
PRECIO = {i + 1: s[2] for i, s in enumerate(SERVICIOS)}

# Grupos de afinidad: de aquí salen las reglas de asociación que descubrirá Apriori
GRUPOS = {
    'barba':    ['Corte clásico', 'Arreglo de barba', 'Afeitado clásico', 'Corte + barba'],
    'moderno':  ['Degradado (fade)', 'Taper fade', 'Corte con diseño', 'Corte + lavado'],
    'premium':  ['Combo premium', 'Corte + barba', 'Pigmentación de barba', 'Lavado de cabello'],
    'familiar': ['Corte infantil', 'Corte clásico', 'Lavado de cabello', 'Corte + lavado'],
}
PESO_GRUPO = {'barba': 0.28, 'moderno': 0.34, 'premium': 0.18, 'familiar': 0.20}

BARBEROS = ['Carlos Andrade', 'Miguel Vera', 'Javier Mendoza', 'Andrés Zambrano']
PESO_BARBERO = [0.34, 0.28, 0.22, 0.16]

OBS = [None, None, None, 'Cliente frecuente', 'Atención sin novedades',
       'Cliente satisfecho con el resultado', 'Se realizó ajuste de acabado',
       'Prefiere corte bajo', 'Pidió producto de peinado', 'Llegó puntual',
       'Servicio solicitado por primera vez', 'Reagendó la cita']

# Tipos de cliente: (peso, rango intervalo medio en días, prob. de abandono, vida media antes de abandonar)
TIPOS = {
    'vip':       (0.05, (7, 11),   0.05, 400),
    'fiel':      (0.22, (14, 24),  0.15, 300),
    'regular':   (0.38, (25, 45),  0.35, 220),
    'ocasional': (0.25, (50, 90),  0.50, 160),
    'una_vez':   (0.10, (200, 400), 0.0, 1),
}


def elegir(rng, pesos):
    r, acum = rng.random(), 0.0
    for k, p in pesos.items():
        acum += p
        if r <= acum:
            return k
    return k


def sql_texto(v):
    return 'NULL' if v is None else "'" + str(v).replace("'", "''") + "'"


def main():
    rng = random.Random(SEMILLA)

    # ---------------- Clientes ----------------
    combos = [(n, a) for n in NOMBRES for a in APELLIDOS]
    rng.shuffle(combos)
    combos = combos[:N_CLIENTES]
    telefonos = set()
    clientes = []
    dias_total = (FECHA_FIN - FECHA_INICIO).days
    for i, (nom, ape) in enumerate(combos):
        # más altas al inicio (negocio que crece y luego se estabiliza)
        d = int(dias_total * 0.93 * (rng.random() ** 1.35))
        reg = FECHA_INICIO + timedelta(days=d)
        while True:
            tel = '09' + ''.join(str(rng.randint(0, 9)) for _ in range(8))
            if tel not in telefonos:
                telefonos.add(tel)
                break
        correo = None if rng.random() < 0.15 else f'cliente{i + 1:04d}@correo-prueba.invalid'
        clientes.append({'nombre': nom, 'apellido': ape, 'tel': tel, 'correo': correo, 'reg': reg})
    clientes.sort(key=lambda c: c['reg'])          # id 1..N en orden de registro

    # ---------------- Atenciones ----------------
    atenciones = []
    for cid, c in enumerate(clientes, start=1):
        tipo = elegir(rng, {k: v[0] for k, v in TIPOS.items()})
        _, (lo, hi), p_aband, vida = TIPOS[tipo]
        media = rng.uniform(lo, hi)
        grupo = elegir(rng, PESO_GRUPO)
        favs = rng.sample(GRUPOS[grupo], k=rng.choice([2, 2, 3]))
        pesos_fav = [0.55, 0.30, 0.15][:len(favs)]
        barbero_fav = rng.choices(BARBEROS, PESO_BARBERO)[0]

        # 4 % de clientes se registran y nunca llegan a atenderse
        if rng.random() < 0.04:
            continue

        fin = FECHA_FIN
        if tipo != 'una_vez' and rng.random() < p_aband:
            fin = min(FECHA_FIN, c['reg'] + timedelta(days=int(rng.expovariate(1 / vida)) + 20))

        fecha = c['reg'] + timedelta(days=rng.randint(0, 6))
        n = 0
        while fecha <= fin:
            if fecha.weekday() == 6:                 # domingo cerrado
                fecha += timedelta(days=1)
                continue
            if tipo == 'una_vez' and n >= 1:
                break
            if fecha > FECHA_FIN:
                break
            if rng.random() < 0.08:                  # variación aleatoria: servicio fuera de lo habitual
                srv = IDX[rng.choice(SERVICIOS)[0]]
            else:
                srv = IDX[rng.choices(favs, pesos_fav)[0]]
            barbero = barbero_fav if rng.random() < 0.70 else rng.choices(BARBEROS, PESO_BARBERO)[0]
            atenciones.append((fecha, cid, srv, barbero, rng.choice(OBS)))
            n += 1
            # intervalo ~ Gamma (regular pero con variación); sábados y viernes más probables
            paso = max(3, int(rng.gammavariate(6, media / 6)))
            fecha = fecha + timedelta(days=paso)
            if rng.random() < 0.35 and fecha.weekday() < 4:
                fecha += timedelta(days=4 - fecha.weekday())     # empuja a viernes

    atenciones.sort(key=lambda a: (a[0], a[1]))

    # ---------------- Escritura del SQL ----------------
    L = []
    L.append('SET NAMES utf8mb4;')
    L.append('USE elegant_men_barber_final;')
    L.append('-- DATOS SIMULADOS (semilla %d) generados con datos/generar_datos.py' % SEMILLA)
    L.append('-- %d clientes, %d servicios, %d atenciones. Teléfonos y correos ficticios.' %
             (len(clientes), len(SERVICIOS), len(atenciones)))
    L.append('')
    L.append('INSERT INTO clientes(nombre,apellido,telefono,correo,fecha_registro,activo) VALUES')
    filas = [f"({sql_texto(c['nombre'])},{sql_texto(c['apellido'])},'{c['tel']}',{sql_texto(c['correo'])},'{c['reg']}',1)"
             for c in clientes]
    L.append(',\n'.join(filas) + ';')
    L.append('')
    L.append('INSERT INTO servicios(nombre,descripcion,precio,duracion_min,activo) VALUES')
    filas = [f"({sql_texto(s[0])},{sql_texto(s[1])},{s[2]:.2f},{s[3]},1)" for s in SERVICIOS]
    L.append(',\n'.join(filas) + ';')
    L.append('')
    L.append('INSERT INTO atenciones(cliente_id,servicio_id,precio,fecha,barbero,observaciones) VALUES')
    filas = [f"({cid},{srv},{PRECIO[srv]:.2f},'{f}',{sql_texto(b)},{sql_texto(o)})"
             for f, cid, srv, b, o in atenciones]
    L.append(',\n'.join(filas) + ';')
    L.append('')
    L.append('-- Los triggers registran automáticamente %d eventos INSERT en auditoria.' %
             (len(clientes) + len(SERVICIOS) + len(atenciones)))

    with open(SALIDA, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print(f'OK -> {os.path.normpath(SALIDA)}')
    print(f'   clientes={len(clientes)}  atenciones={len(atenciones)}  '
          f'rango={atenciones[0][0]}..{atenciones[-1][0]}')


if __name__ == '__main__':
    main()
