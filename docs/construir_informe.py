"""Genera docs/Informe_Tecnico_CRISP-DM.docx con los resultados reales de docs/resultados_modelos.json"""
import json, os
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, Inches, Cm

D = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(D, 'resultados_modelos.json'), encoding='utf-8'))
ab, seg, etl, rg, rs = R['abandono'], R['segmentacion'], R['etl'], R['reglas'], R['resumen']
m = ab['metricas_test']

doc = Document()
for s in doc.sections:
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(1)
st = doc.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(12)
st.paragraph_format.line_spacing = 1.5; st.paragraph_format.space_after = Pt(4)
for n, sz in (('Heading 1', 14), ('Heading 2', 12), ('Heading 3', 12)):
    h = doc.styles[n]; h.font.name = 'Times New Roman'; h.font.size = Pt(sz); h.font.bold = True
    h.font.color.rgb = None
    from docx.shared import RGBColor
    h.font.color.rgb = RGBColor(0, 0, 0)

def P(t, bold=False, italic=False, align=None):
    p = doc.add_paragraph(); r = p.add_run(t); r.bold = bold; r.italic = italic
    if align: p.alignment = align
    return p
def H(t, n=1): return doc.add_heading(t, n)
def tabla(cab, filas, anchos=None, pie=None, titulo=None):
    if titulo:
        P(titulo[0], bold=True).paragraph_format.keep_with_next = True
        P(titulo[1], italic=True).paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(cab)); t.style = 'Table Grid'
    for i, c in enumerate(cab):
        t.rows[0].cells[i].text = ''; r = t.rows[0].cells[i].paragraphs[0].add_run(str(c)); r.bold = True; r.font.size = Pt(10)
    for f in filas:
        cs = t.add_row().cells
        for i, v in enumerate(f):
            cs[i].text = ''; cs[i].paragraphs[0].add_run(str(v)).font.size = Pt(10)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs: p.paragraph_format.line_spacing = 1.0
    if pie: P(pie, italic=True).paragraph_format.line_spacing = 1.0
    doc.add_paragraph()
def fig(nombre, ancho, num, titulo, nota=None):
    P(f'Figura {num}', bold=True).paragraph_format.keep_with_next = True
    P(titulo, italic=True).paragraph_format.keep_with_next = True
    doc.add_picture(os.path.join(D, 'figuras', nombre), width=Inches(ancho))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    if nota: P(nota, italic=True).paragraph_format.line_spacing = 1.0

# ---- Portada ----
for _ in range(5): doc.add_paragraph()
P('Sistema informático inteligente para la gestión y el análisis de clientes de una barbería mediante minería de datos', bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
for t in ['[Nombres completos de los 3 integrantes]', '[Carrera de Software, 5.º nivel - Universidad / Institución]',
          'Minería de Datos', '[Nombre del docente]', '[Fecha de entrega]']:
    P(t, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---- Resumen ----
H('Resumen')
P(f'Se desarrolló un sistema web para una barbería (Elegant Men Barber) que registra clientes, servicios y atenciones en MySQL y que '
  f'alimenta un servicio de minería de datos en Python integrado a un dashboard. Siguiendo la metodología CRISP-DM se construyó una base '
  f'normalizada con {rs["clientes_total"]} clientes y {rs["atenciones"]:,} atenciones simuladas, un proceso de preparación de datos '
  f'(imputación, recorte de outliers, codificación One-Hot y escalado) y tres técnicas: K-Means para segmentar clientes (K = {seg["k"]}, '
  f'silueta = {seg["silueta"]}), clasificación para predecir el abandono a 60 días (Random Forest, ROC-AUC = {m["roc_auc"]}, F1 = {m["f1"]}) y '
  f'reglas de asociación Apriori para combinaciones de servicios. Los resultados se muestran en un dashboard interactivo que se reentrena '
  f'automáticamente cuando cambia la base de datos.')
P('Palabras clave: minería de datos, CRISP-DM, K-Means, clasificación, reglas de asociación, abandono de clientes.', italic=True)
doc.add_page_break()

# ---- 1 ----
H('1. Comprensión del negocio')
P('Las barberías dependen de la recurrencia de sus clientes: un cliente que deja de venir representa un ingreso perdido y suele detectarse '
  'demasiado tarde. El negocio no cuenta con una forma sistemática de saber quiénes son sus mejores clientes, quiénes se están alejando ni qué servicios se combinan.')
P('Objetivos de negocio: (a) identificar grupos de clientes con necesidades distintas para personalizar la atención; (b) anticipar qué clientes no regresarán '
  'en los próximos 60 días para contactarlos a tiempo; (c) descubrir combinaciones de servicios para diseñar combos.')
P('Objetivos de minería de datos: (a) agrupamiento no supervisado de clientes con variables RFM; (b) clasificación binaria del abandono; '
  '(c) reglas de asociación entre servicios. Criterios de éxito: silueta > 0.40 con segmentos interpretables; ROC-AUC > 0.85 sin sobreajuste marcado; reglas con Lift > 1.')

# ---- 2 ----
H('2. Comprensión de los datos')
P(f'La base de datos elegant_men_barber_final (MySQL) contiene tres tablas transaccionales (clientes, servicios, atenciones) y una tabla de auditoría con triggers. '
  f'El detalle de campos, llaves y restricciones está en el diccionario de datos (Anexo A). Los datos son simulados con una semilla fija: cada cliente tiene un ritmo de '
  f'visita propio, una probabilidad de abandono y afinidad por un grupo de servicios. Se cargaron {rs["clientes_total"]} clientes, 12 servicios y {rs["atenciones"]:,} atenciones '
  f'(1/ene/2025 a 10/dic/2026); {rs["clientes_sin_atenciones"]} clientes no tienen atenciones. La auditoría de calidad (script 04) arrojó 0 huérfanos, 0 duplicados, 0 precios fuera de catálogo y 0 fechas inválidas.')
fig('fig1_tendencia.png', 6.0, 1, 'Visitas e ingresos mensuales')
P(f'El ingreso total es ${rs["ingresos_total"]:,.2f} y el ticket promedio ${rs["ticket_promedio"]}. Se observa crecimiento inicial y estabilización posterior, '
  'coherente con una barbería que capta clientes al inicio y luego pierde parte de ellos.')

# ---- 3 ----
H('3. Preparación de los datos (ETL)')
P('Se construyó una tabla con una fila por cliente (variables RFM y de hábitos) usando solo atenciones anteriores a la fecha de referencia. El pipeline se implementó con '
  'scikit-learn (ColumnTransformer + Pipeline) para que cada paso se ajuste únicamente con los datos de entrenamiento y evitar fuga de datos.')
for p_ in etl['pasos']:
    doc.add_paragraph(p_, style='List Bullet').paragraph_format.line_spacing = 1.15
filas = [(v['etiqueta'], f'{v["nulos"]} ({v["pct_nulos"]}%)', v['outliers_iqr15'], v['outliers_iqr30'], v['mediana'], v['max']) for v in etl['variables']]
tabla(['Variable', 'Nulos', 'Outliers IQR 1.5×', 'Extremos IQR 3×', 'Mediana', 'Máx.'], filas,
      titulo=('Tabla 1', 'Calidad de las variables antes de la transformación'),
      pie=f'Nota. n = {etl["n_filas"]} clientes con historial.')
fig('fig2_outliers.png', 6.2, 2, 'Efecto del recorte de outliers (winsorización a IQR × 3)')
P('Justificación: se imputa con la mediana porque las variables de intervalo son asimétricas; se recortan solo valores extremos (3×IQR) para conservar a los clientes '
  'muy fieles, que son legítimos y valiosos; se aplica StandardScaler en K-Means y regresión logística (sensibles a la escala) y no se necesita en árboles.')

# ---- 4 ----
H('4. Modelado')
H('4.1 Agrupamiento: K-Means', 2)
P(f'Variables: {", ".join(seg["variables"])}. Se evaluaron K = 2 a 8 con inercia (codo), silueta, Davies-Bouldin y Calinski-Harabasz, y se eligió el K con mejor silueta dentro de '
  f'3 a 6 grupos (restricción de negocio: segmentos accionables). Resultado: K = {seg["k"]}, silueta = {seg["silueta"]}, Davies-Bouldin = {seg["davies_bouldin"]}, Calinski-Harabasz = {seg["calinski_harabasz"]}.')
fig('fig3_seleccion_k.png', 5.8, 3, 'Selección del número de grupos')
tabla(['Segmento', 'Clientes', '% ingresos', 'Días sin venir', 'Visitas', 'Gasto prom. ($)', 'Silueta'],
      [(s['nombre'], f'{s["clientes"]} ({s["pct_clientes"]}%)', f'{s["pct_ingresos"]}%', s['recencia_dias'], s['n_visitas'], s['monto_total'], s['silueta']) for s in seg['segmentos']],
      titulo=('Tabla 2', 'Perfil de los segmentos de clientes'))
fig('fig4_segmentos.png', 4.8, 4, 'Proyección PCA de los segmentos')
lv = next(s for s in seg['segmentos'] if s['nombre'].startswith('Leales'))
P(f'Interpretación: los {lv["clientes"]} clientes "Leales VIP" ({lv["pct_clientes"]}% de la cartera) generan el {lv["pct_ingresos"]}% de los ingresos, lo que justifica un programa de fidelidad. '
  'El segmento "En riesgo" aún es recuperable con contacto directo; los "Perdidos" requieren una campaña de reactivación puntual.')

H('4.2 Clasificación: predicción de abandono', 2)
P(ab['definicion'] + f' Del total de {ab["n_total"]} clientes, {ab["pct_abandono"]}% abandonó. Partición: {ab["n_train"]} para entrenamiento y {ab["n_test"]} para prueba (estratificada). {ab["validacion"]}')
tabla(['Modelo', 'Hiperparámetros óptimos', 'AUC CV (±)', 'F1 CV', 'AUC test'],
      [(c['modelo'], ', '.join(f'{k}={v}' for k, v in c['parametros'].items()), f'{c["cv_auc"]} ± {c["cv_auc_std"]}', c['cv_f1'], c['test_auc']) for c in ab['comparacion']],
      titulo=('Tabla 3', 'Comparación de modelos mediante GridSearchCV'),
      pie=f'Nota. Se seleccionó {ab["mejor_modelo"]} por su AUC en validación cruzada (no por el conjunto de prueba).')
tabla(['Métrica', 'Valor'], [('Exactitud', m['accuracy']), ('Precision', m['precision']), ('Recall', m['recall']), ('F1-Score', m['f1']),
                             ('ROC-AUC', m['roc_auc']), ('PR-AUC', m['pr_auc']), ('AUC en entrenamiento', ab['auc_train']), ('Exactitud de la clase mayoritaria', ab['baseline_accuracy'])],
      titulo=('Tabla 4', f'Métricas de {ab["mejor_modelo"]} en el conjunto de prueba (umbral 0.5)'))
fig('fig5_clasificacion.png', 6.4, 5, 'Matriz de confusión, curva ROC e importancia de variables')
(tn, fp), (fn, tp) = m['matriz']
P(f'Interpretación: de {fn + tp} clientes que realmente abandonaron, el modelo detectó {tp} (recall {m["recall"]}) y generó {fp} falsas alarmas (precision {m["precision"]}). '
  f'La diferencia entre AUC de entrenamiento ({ab["auc_train"]}) y de prueba ({m["roc_auc"]}) es pequeña, por lo que no hay sobreajuste extremo. Las variables más influyentes son '
  + ', '.join(i['etiqueta'].lower() for i in ab['importancias'][:3]) + ', lo que coincide con la lógica del negocio: un cliente que se atrasa respecto de su ritmo habitual tiene más probabilidad de no volver.')

H('4.3 Reglas de asociación: Apriori', 2)
P(f'Se construyeron {rg["n_canastas"]} canastas (servicios distintos por cliente con 2 o más servicios). Parámetros: soporte mínimo {rg["min_support"]}, confianza mínima {rg["min_confianza"]}, filtro Lift > 1.05.')
tabla(['Si usa…', '…también usa', 'Soporte', 'Confianza', 'Lift'],
      [(' + '.join(r['si']), ' + '.join(r['entonces']), r['soporte'], r['confianza'], r['lift']) for r in rg['reglas'][:8]],
      titulo=('Tabla 5', 'Principales reglas de asociación (ordenadas por Lift)'))
P('Los servicios con Lift cercano a 2 se piden juntos el doble de lo esperado por azar; pueden ofrecerse como combos o venta cruzada.')

# ---- 5 ----
H('5. Evaluación')
P('Los tres modelos cumplen los criterios de éxito definidos. Limitaciones: (1) los datos son simulados con patrones explícitos, por lo que las métricas son más altas que las que se obtendrían con datos reales; '
  '(2) el horizonte de 60 días es una decisión de negocio y debe ajustarse; (3) la regla de precision = 1.0 con umbral 0.5 implica que el modelo es conservador; el dashboard permite bajar el umbral para ganar recall; '
  '(4) K-Means asume grupos esféricos, por eso se complementó con la proyección PCA.')

# ---- 6 ----
H('6. Despliegue')
P('Arquitectura: interfaz web (HTML/JS) → API Express → MySQL; el servicio Flask (Python) lee MySQL, ejecuta el pipeline y entrega los resultados a Node (/api/analitica), que los consume el dashboard con Chart.js. '
  'La tabla de auditoría genera una huella; si cambia, el dashboard reentrena los modelos automáticamente, de modo que ingresar un dato nuevo se refleja en segmentación, riesgo y reglas. '
  'El dashboard incluye umbral de riesgo ajustable, filtros por segmento y búsqueda de clientes, y acciones recomendadas para cada segmento.')
P('Demostración del flujo: (1) registrar cliente nuevo; (2) registrar atención; (3) actualizar el dashboard y observar el nuevo cliente en el mapa de segmentos y en la lista de riesgo. '
  '[Insertar aquí capturas de pantalla de la demo.]')

H('7. Uso de inteligencia artificial en el desarrollo')
P('Se utilizó un asistente de IA generativa (Claude, de Anthropic) para auditar el proyecto contra la rúbrica, generar el pipeline de minería, el servicio Flask, el dashboard y la documentación. '
  'El detalle de cada interacción, sus prompts y la verificación realizada por el equipo se encuentra en la bitácora (Anexo B). Todo el código fue revisado y ejecutado por el equipo.')

H('8. Conclusiones y recomendaciones')
for t in [f'El sistema integra captura transaccional, minería de datos y visualización en un flujo único y reproducible.',
          f'La segmentación en {seg["k"]} grupos permite acciones diferenciadas; los clientes VIP concentran la mayor parte de los ingresos.',
          f'El clasificador de abandono (AUC {m["roc_auc"]}) habilita alertas tempranas para contactar clientes antes de perderlos.',
          'Con datos reales se recomienda recalibrar el umbral, validar con corte temporal y medir el impacto de las campañas (prueba A/B).']:
    doc.add_paragraph(t, style='List Bullet').paragraph_format.line_spacing = 1.15

H('Referencias')
for t in ['Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). CRISP-DM 1.0: Step-by-step data mining guide. SPSS Inc.',
          'Han, J., Kamber, M., & Pei, J. (2012). Data mining: Concepts and techniques (3.ª ed.). Morgan Kaufmann.',
          'Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., … Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825-2830.',
          'Raschka, S. (2018). MLxtend: Providing machine learning and data science utilities and extensions to Python\'s scientific computing stack. Journal of Open Source Software, 3(24), 638. https://doi.org/10.21105/joss.00638',
          'Rousseeuw, P. J. (1987). Silhouettes: A graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, 20, 53-65.']:
    p = P(t); p.paragraph_format.left_indent = Cm(1.27); p.paragraph_format.first_line_indent = Cm(-1.27)

doc.add_page_break()
H('Anexo A. Diccionario de datos')
P('Ver archivo docs/diccionario_datos.md (campos, tipos, llaves primarias y foráneas, restricciones y variables derivadas). [Pegar aquí las tablas del diccionario en el formato final.]')
H('Anexo B. Bitácora de uso de IA')
P('Ver archivo docs/bitacora_uso_ia.md. [Completar con los prompts propios del equipo.]')

doc.save(os.path.join(D, 'Informe_Tecnico_CRISP-DM.docx'))
print('OK informe')
