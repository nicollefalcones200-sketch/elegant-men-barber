# Elegant Men Barber - Sistema transaccional + minería de datos

Proyecto final de Minería de Datos. Flujo completo: **interfaz web → MySQL → modelos en Python → dashboard**.

| Capa | Tecnología | Carpeta |
|---|---|---|
| Base de datos | MySQL 8 / MariaDB | `sql/` |
| Sistema transaccional (CRUD) | Node.js + Express + HTML/JS | `server.js`, `rutas/`, `frontend/` |
| Minería de datos | Python (pandas, scikit-learn, mlxtend, Flask) | `ml/` |
| Dashboard analítico | Chart.js (incluido en `frontend/vendor`) | `frontend/dashboard.*` |
| Datos simulados | Generador con semilla fija | `datos/` |
| Documentación | Diccionario, bitácora IA, informe CRISP-DM | `docs/` |

## Técnicas de minería implementadas
1. **Agrupamiento - K-Means** (segmentación RFM; K por silueta/codo; Davies-Bouldin, Calinski-Harabasz).
2. **Clasificación - abandono de clientes** (¿no volverá en 60 días?): Regresión logística, Árbol de decisión y
   Random Forest con GridSearchCV (5 folds), hold-out 75/25, matriz de confusión, Precision, Recall, F1, ROC-AUC,
   importancia por permutación.
3. **Reglas de asociación - Apriori** (combinaciones de servicios; soporte, confianza, Lift).
4. **ETL**: imputación (mediana), outliers (IQR), One-Hot, StandardScaler, sin fuga de datos.

## Puesta en marcha

### 1. Base de datos (phpMyAdmin o consola)
Importar en este orden: `sql/01_esquema.sql` → `sql/02_datos.sql` → (opcional) `03_verificacion.sql`, `04_auditoria_calidad.sql`.
Por consola: `mysql -u root --default-character-set=utf8mb4 < sql/01_esquema.sql` y luego `mysql -u root < sql/02_datos.sql`.
Para regenerar los datos: `python datos/generar_datos.py` (600 clientes, ~7,000 atenciones).

### 2. Configuración
Copiar `.env.example` a `.env` y ajustar usuario/clave de MySQL.

### 3. Sistema web (Node ≥ 18)
```
npm install
npm start            # http://localhost:5000   (usuario de prueba: admin / 1234)
```

### 4. Servicio de minería (Python ≥ 3.10) - en otra terminal
```
pip install -r ml/requirements.txt
python ml/app.py     # http://localhost:8000
```
En Windows se pueden abrir ambos con `iniciar.bat`.

### 5. Usar
Abrir http://localhost:5000 → Menú → **Dashboard**. La primera carga entrena los modelos (~20 s).
Si se registra un cliente/atención nuevo, **Actualizar** detecta el cambio (huella de la tabla `auditoria`)
y reentrena automáticamente; **Reentrenar modelos** fuerza el proceso.

## Demo sugerida (10 min)
1. Dashboard: mostrar KPIs, segmentos, métricas y alertas de abandono (anotar cifras).
2. Clientes → registrar un cliente nuevo; Registrar atención → asignarle un servicio (fecha de hoy o la última fecha de datos).
3. Volver al Dashboard → Actualizar: los modelos se reentrenan, cambian los conteos y el cliente nuevo aparece segmentado.
4. Explicar ETL (pestaña "Preparación de datos"), métricas y la lectura de negocio de cada segmento.

## Scripts adicionales
- `python ml/pipeline.py` - ejecuta el pipeline completo e imprime métricas en consola.
- `python ml/generar_figuras.py` - guarda `docs/resultados_modelos.json` y las figuras del informe.

## Limitaciones (declararlas en la sustentación)
- Los datos son **simulados** con patrones (frecuencia, abandono, afinidad de servicios); las métricas altas reflejan esa estructura y serían menores con datos reales.
- La fecha de referencia del análisis es la última atención registrada.
- El login (`admin/1234`) es de práctica; no usar en producción.
