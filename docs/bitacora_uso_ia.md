# Bitácora de uso de asistentes de IA

> **Importante para el equipo:** esta bitácora debe reflejar lo que *ustedes* realmente hicieron. Abajo está
> el registro de la sesión en que se completó el proyecto (verídico). Añadan al inicio las sesiones anteriores
> (esquema SQL, rutas Express, frontend) con sus prompts reales; si no los conservan, descríbanlos con honestidad.

| # | Fecha | Herramienta | Fase CRISP-DM | Prompt / solicitud (resumen) | Qué produjo la IA | Verificación y ajustes del equipo |
|---|---|---|---|---|---|---|
| 1 | 12/12/2026 | Claude (Anthropic) | Comprensión del negocio | "Analiza muy bien este proyecto y dime si cumple con el Word (rúbrica) que te mandé" | Auditoría criterio por criterio: BD y CRUD cumplían; faltaban ETL, modelos y dashboard analítico | Se contrastó con la rúbrica del Word |
| 2 | 12/12/2026 | Claude | Comprensión de los datos | "Necesito que cumpla con lo requerido por la rúbrica, ayúdame" | Detectó que los datos eran rotatorios (sin patrones) y propuso `datos/generar_datos.py` (semilla fija) | Se ejecutó `04_auditoria_calidad.sql`: 0 huérfanos, 0 duplicados, 0 precios fuera de catálogo |
| 3 | 12/12/2026 | Claude | Preparación (ETL) | Pipeline de limpieza | `ml/pipeline.py`: imputación por mediana, recorte IQR×3, One-Hot, StandardScaler, sin fuga de datos | Se revisó el informe de nulos/outliers en el dashboard (pestaña "Preparación de datos") |
| 4 | 12/12/2026 | Claude | Modelado | Dos+ técnicas de minería sobre la BD | K-Means (RFM), clasificación de abandono (LR / Árbol / RF con GridSearchCV) y Apriori | Se comprobó train vs test (AUC 0.97 vs 0.95) y silueta; se eligió el modelo por CV, no por test |
| 5 | 12/12/2026 | Claude | Despliegue | Dashboard integrado al sistema | Servicio Flask (`ml/app.py`), ruta Node `/api/analitica`, `dashboard.html/js` con Chart.js | Prueba de extremo a extremo: alta de cliente + atención → el dashboard reentrena y cambia |
| 6 | 12/12/2026 | Claude | Evaluación | Documentación | README, diccionario de datos, esta bitácora e informe CRISP-DM | El equipo debe leer, entender y poder explicar cada parte en la sustentación |

## Reflexión sobre el uso de IA (completar con sus propias palabras)
- Qué tareas aceleró la IA (código repetitivo, validaciones, gráficos).
- Qué errores o decisiones tuvieron que corregir o justificar ustedes (p. ej. definir "abandono", evitar fuga de datos).
- Límites: los datos son simulados, por lo que las métricas son optimistas respecto a un negocio real.
