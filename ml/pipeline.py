"""
Pipeline de minería de datos - Elegant Men Barber
=================================================
Metodología CRISP-DM aplicada directamente sobre la base de datos MySQL del sistema.

Fases implementadas aquí:
  3. Preparación de datos (ETL): nulos, outliers (IQR), One-Hot, StandardScaler.
  4. Modelado:
        A) Agrupamiento  -> K-Means (segmentación RFM de clientes)
        B) Clasificación -> Regresión logística / Árbol de decisión / Random Forest
                            (predicción de abandono: ¿no volverá en 60 días?)
        C) Reglas de asociación -> Apriori (combinaciones de servicios, métrica Lift)
  5. Evaluación: train/test estratificado, validación cruzada, GridSearchCV,
     matriz de confusión, Precision, Recall, F1, ROC-AUC, Silueta, Lift.

Todo se recalcula desde MySQL cada vez que cambian los datos (ver huella_bd()).
"""
import os
import warnings
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pymysql
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, calinski_harabasz_score,
                             confusion_matrix, davies_bouldin_score, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve, silhouette_samples,
                             silhouette_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings('ignore')

SEMILLA = 42
HORIZONTE_DIAS = 60           # "abandono" = no regresa en los siguientes 60 días

COLS_NUM = ['n_visitas', 'recencia_dias', 'monto_total', 'ticket_prom', 'intervalo_prom',
            'intervalo_std', 'antiguedad_dias', 'visitas_90d', 'servicios_distintos',
            'frecuencia_mensual', 'atraso_relativo']
COLS_BIN = ['sin_intervalo']
COLS_CAT = ['servicio_fav', 'barbero_fav']
COLS_RFM = ['recencia_dias', 'n_visitas', 'monto_total', 'intervalo_prom']

ETIQUETAS = {
    'n_visitas': 'Número de visitas', 'recencia_dias': 'Días desde la última visita',
    'monto_total': 'Gasto total ($)', 'ticket_prom': 'Ticket promedio ($)',
    'intervalo_prom': 'Intervalo medio entre visitas (días)', 'intervalo_std': 'Variabilidad del intervalo',
    'antiguedad_dias': 'Antigüedad del cliente (días)', 'visitas_90d': 'Visitas en últimos 90 días',
    'servicios_distintos': 'Servicios distintos usados', 'frecuencia_mensual': 'Visitas por mes',
    'atraso_relativo': 'Atraso vs. su ritmo habitual', 'sin_intervalo': 'Sin historial de intervalo',
    'servicio_fav': 'Servicio favorito', 'barbero_fav': 'Barbero favorito',
}


# ----------------------------------------------------------------------------
# Conexión a MySQL
# ----------------------------------------------------------------------------
def _cargar_env():
    """Lee ../.env (el mismo que usa Node) sin depender de python-dotenv."""
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env')
    if os.path.exists(ruta):
        with open(ruta, encoding='utf-8') as fh:
            for linea in fh:
                linea = linea.strip()
                if linea and not linea.startswith('#') and '=' in linea:
                    k, v = linea.split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_cargar_env()


def conectar():
    return pymysql.connect(
        host=os.getenv('DB_HOST', 'localhost'), port=int(os.getenv('DB_PORT', 3306)),
        user=os.getenv('DB_USER', 'root'), password=os.getenv('DB_PASSWORD', ''),
        database=os.getenv('DB_NAME', 'elegant_men_barber_final'),
        charset='utf8mb4', cursorclass=pymysql.cursors.DictCursor)


def huella_bd():
    """Huella barata del estado de la BD. La tabla auditoria registra (por triggers) TODO
    INSERT/UPDATE/DELETE, así que si cambia algo cambia esta huella => se reentrena solo."""
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT COUNT(*) AS n, COALESCE(MAX(id),0) AS m FROM auditoria')
            r = cur.fetchone()
        return f"{r['n']}-{r['m']}"
    finally:
        conn.close()


def cargar_datos():
    conn = conectar()
    try:
        with conn.cursor() as cur:
            cur.execute('SELECT id, nombre, apellido, telefono, correo, fecha_registro, activo FROM clientes')
            clientes = pd.DataFrame(cur.fetchall())
            cur.execute("""SELECT a.id, a.cliente_id, a.servicio_id, s.nombre AS servicio,
                                  a.precio, a.fecha, a.barbero
                           FROM atenciones a JOIN servicios s ON s.id = a.servicio_id""")
            aten = pd.DataFrame(cur.fetchall())
    finally:
        conn.close()
    if clientes.empty or aten.empty:
        raise ValueError('La base de datos no tiene clientes o atenciones suficientes.')
    clientes['fecha_registro'] = pd.to_datetime(clientes['fecha_registro'])
    aten['fecha'] = pd.to_datetime(aten['fecha'])
    aten['precio'] = aten['precio'].astype(float)
    return clientes, aten


# ----------------------------------------------------------------------------
# Ingeniería de características (por cliente, "como si hoy fuera ref")
# ----------------------------------------------------------------------------
def construir_features(clientes, aten, ref):
    """Una fila por cliente con >= 1 visita hasta la fecha `ref` (usa SOLO datos <= ref,
    de modo que no haya fuga de información del futuro)."""
    a = aten[aten['fecha'] <= ref].sort_values(['cliente_id', 'fecha']).copy()
    if a.empty:
        return pd.DataFrame()
    g = a.groupby('cliente_id')
    base = g.agg(n_visitas=('id', 'count'), ultima=('fecha', 'max'), monto_total=('precio', 'sum'),
                 servicios_distintos=('servicio_id', 'nunique'))
    base['ticket_prom'] = base['monto_total'] / base['n_visitas']
    a['gap'] = g['fecha'].diff().dt.days
    base['intervalo_prom'] = a.groupby('cliente_id')['gap'].mean()
    base['intervalo_std'] = a.groupby('cliente_id')['gap'].std()
    ult90 = a[a['fecha'] > ref - timedelta(days=90)].groupby('cliente_id').size()
    base['visitas_90d'] = ult90.reindex(base.index).fillna(0)
    base['servicio_fav'] = a.groupby('cliente_id')['servicio'].agg(lambda s: s.mode().iloc[0])
    base['barbero_fav'] = a.groupby('cliente_id')['barbero'].agg(lambda s: s.mode().iloc[0])

    df = base.reset_index().merge(
        clientes[['id', 'nombre', 'apellido', 'telefono', 'fecha_registro']],
        left_on='cliente_id', right_on='id', how='inner').drop(columns='id')
    df = df[df['fecha_registro'] <= ref].copy()
    df['recencia_dias'] = (ref - df['ultima']).dt.days
    df['antiguedad_dias'] = (ref - df['fecha_registro']).dt.days.clip(lower=0)
    df['frecuencia_mensual'] = df['n_visitas'] / np.maximum(df['antiguedad_dias'] / 30.4, 1)
    df['atraso_relativo'] = np.where(df['intervalo_prom'] > 0, df['recencia_dias'] / df['intervalo_prom'], np.nan)
    df['sin_intervalo'] = df['intervalo_prom'].isna().astype(int)
    df['cliente'] = df['nombre'] + ' ' + df['apellido']
    return df.reset_index(drop=True)


# ----------------------------------------------------------------------------
# Transformadores del ETL
# ----------------------------------------------------------------------------
class IQRClipper(BaseEstimator, TransformerMixin):
    """Winsorización por rango intercuartílico. Los límites se aprenden SOLO con el conjunto
    de entrenamiento (evita data leakage). k=3 => "fences externos": se recortan solo
    los valores extremos y se conserva la señal de los clientes muy fieles (VIP).
    Si IQR = 0 (variable casi constante) se usan los percentiles 1 y 99."""

    def __init__(self, k=3.0):
        self.k = k

    def fit(self, X, y=None):
        X = np.asarray(X, dtype=float)
        q1, q3 = np.nanpercentile(X, [25, 75], axis=0)
        iqr = q3 - q1
        p1, p99 = np.nanpercentile(X, [1, 99], axis=0)
        self.bajo_ = np.where(iqr > 0, q1 - self.k * iqr, p1)
        self.alto_ = np.where(iqr > 0, q3 + self.k * iqr, p99)
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.bajo_, self.alto_)


def preprocesador(escalar=True):
    """ColumnTransformer: imputación (mediana) -> recorte de outliers -> [StandardScaler]
    para numéricas; One-Hot para categóricas; binarias sin tocar."""
    pasos_num = [('imp', SimpleImputer(strategy='median')), ('clip', IQRClipper(k=3.0))]
    if escalar:
        pasos_num.append(('esc', StandardScaler()))
    return ColumnTransformer([
        ('num', Pipeline(pasos_num), COLS_NUM),
        ('bin', 'passthrough', COLS_BIN),
        ('cat', OneHotEncoder(handle_unknown='ignore'), COLS_CAT),
    ])


def informe_etl(f):
    """Diagnóstico de calidad de la tabla de características (antes de transformar)."""
    filas = []
    for c in COLS_NUM:
        s = f[c]
        nulos = int(s.isna().sum())
        v = s.dropna()
        q1, q3 = v.quantile([.25, .75])
        iqr = q3 - q1
        o15 = int(((v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)).sum()) if iqr > 0 else 0
        o30 = int(((v < q1 - 3 * iqr) | (v > q3 + 3 * iqr)).sum()) if iqr > 0 else 0
        filas.append({
            'variable': c, 'etiqueta': ETIQUETAS[c], 'nulos': nulos,
            'pct_nulos': round(100 * nulos / len(f), 1), 'outliers_iqr15': o15, 'outliers_iqr30': o30,
            'media': round(float(v.mean()), 2), 'desv': round(float(v.std()), 2),
            'min': round(float(v.min()), 2), 'mediana': round(float(v.median()), 2),
            'max': round(float(v.max()), 2),
            'tratamiento': ('Imputación mediana; ' if nulos else '') + 'recorte IQR×3; StandardScaler',
        })
    return {
        'n_filas': int(len(f)), 'variables': filas,
        'pasos': [
            'Extracción desde MySQL (clientes, atenciones, servicios) y construcción de variables por cliente (RFM + hábitos).',
            'Nulos: intervalo_prom/intervalo_std/atraso_relativo faltan en clientes con 0-1 intervalos -> imputación por mediana (ajustada solo con train) + bandera sin_intervalo.',
            'Outliers: detección por IQR (1.5×) y recorte (winsorización) con fences externos (3×) aprendidos solo con train.',
            'Codificación: One-Hot para servicio_fav y barbero_fav (categorías nominales, sin orden).',
            'Escalado: StandardScaler en K-Means y Regresión Logística (basados en distancias/gradiente); en Árbol y Random Forest el escalado es innecesario (invariantes a la escala).',
            'Sin fuga de datos: las características usan solo atenciones <= fecha de corte; la etiqueta usa solo los 60 días posteriores; imputador/recortador/escalador se ajustan dentro de cada fold.',
        ],
        'categoricas': {c: sorted(f[c].unique().tolist()) for c in COLS_CAT},
    }


# ----------------------------------------------------------------------------
# Modelo 1: K-Means (agrupamiento / segmentación)
# ----------------------------------------------------------------------------
RECOMENDACION = {
    'Leales VIP': 'Programa de fidelidad y beneficios exclusivos; cuidar la experiencia.',
    'Regulares': 'Mantener ritmo: recordatorio de próxima cita y venta cruzada de servicios.',
    'En riesgo': 'Contactar por WhatsApp con promoción de regreso antes de que se pierdan.',
    'Perdidos': 'Campaña de reactivación puntual (descuento fuerte); bajo costo de intento.',
    'Nuevos u ocasionales': 'Fomentar segunda visita: descuento en la próxima cita.',
}


def _nombrar_segmentos(perfil):
    """Asigna nombre de negocio según el centroide (en unidades originales)."""
    q75_f = perfil['n_visitas'].quantile(.75)
    nombres, usados = [], {}
    for _, r in perfil.iterrows():
        if r['recencia_dias'] > 150:
            n = 'Perdidos'
        elif r['recencia_dias'] > 60:
            n = 'En riesgo'
        elif r['n_visitas'] >= q75_f and r['n_visitas'] > 6:
            n = 'Leales VIP'
        elif r['n_visitas'] <= 2.5:
            n = 'Nuevos u ocasionales'
        else:
            n = 'Regulares'
        usados[n] = usados.get(n, 0) + 1
        nombres.append(n if usados[n] == 1 else f'{n} ({usados[n]})')
    return nombres


def segmentar(f):
    X = f[COLS_RFM].copy()
    pre = Pipeline([('imp', SimpleImputer(strategy='median')), ('clip', IQRClipper(3.0)),
                    ('esc', StandardScaler())])
    Z = pre.fit_transform(X)

    barrido = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=20, random_state=SEMILLA).fit(Z)
        barrido.append({'k': k, 'inercia': round(float(km.inertia_), 1),
                        'silueta': round(float(silhouette_score(Z, km.labels_)), 4),
                        'davies_bouldin': round(float(davies_bouldin_score(Z, km.labels_)), 4),
                        'calinski_harabasz': round(float(calinski_harabasz_score(Z, km.labels_)), 1)})
    # Restricción de negocio: entre 3 y 6 segmentos (accionables); se elige la mejor silueta.
    candidatos = [b for b in barrido if 3 <= b['k'] <= 6]
    k_opt = max(candidatos, key=lambda b: b['silueta'])['k']

    km = KMeans(n_clusters=k_opt, n_init=20, random_state=SEMILLA).fit(Z)
    f = f.copy()
    f['_c'] = km.labels_
    perfil = f.groupby('_c').agg(n=('cliente_id', 'count'), recencia_dias=('recencia_dias', 'mean'),
                                 n_visitas=('n_visitas', 'mean'), monto_total=('monto_total', 'mean'),
                                 intervalo_prom=('intervalo_prom', 'mean'),
                                 ingresos=('monto_total', 'sum')).sort_values('recencia_dias')
    perfil['nombre'] = _nombrar_segmentos(perfil)
    mapa = perfil['nombre'].to_dict()
    f['segmento'] = f['_c'].map(mapa)

    sil_i = silhouette_samples(Z, km.labels_)
    f['_sil'] = sil_i
    pca = PCA(n_components=2, random_state=SEMILLA).fit(Z)
    P = pca.transform(Z)
    f['_px'], f['_py'] = P[:, 0], P[:, 1]

    total_ing = float(f['monto_total'].sum())
    segmentos = []
    for c, r in perfil.iterrows():
        sub = f[f['_c'] == c]
        segmentos.append({
            'nombre': r['nombre'], 'clientes': int(r['n']),
            'pct_clientes': round(100 * r['n'] / len(f), 1),
            'recencia_dias': round(float(r['recencia_dias']), 1), 'n_visitas': round(float(r['n_visitas']), 1),
            'monto_total': round(float(r['monto_total']), 2),
            'intervalo_prom': None if pd.isna(r['intervalo_prom']) else round(float(r['intervalo_prom']), 1),
            'pct_ingresos': round(100 * float(r['ingresos']) / total_ing, 1),
            'silueta': round(float(sub['_sil'].mean()), 3),
            'recomendacion': RECOMENDACION.get(r['nombre'].split(' (')[0], ''),
        })
    puntos = [{'x': round(float(a), 3), 'y': round(float(b), 3), 's': s, 'id': int(i), 'c': c}
              for a, b, s, i, c in zip(f['_px'], f['_py'], f['segmento'], f['cliente_id'], f['cliente'])]
    resultado = {
        'k': int(k_opt), 'silueta': round(float(silhouette_score(Z, km.labels_)), 4),
        'davies_bouldin': round(float(davies_bouldin_score(Z, km.labels_)), 4),
        'calinski_harabasz': round(float(calinski_harabasz_score(Z, km.labels_)), 1),
        'variables': COLS_RFM, 'barrido_k': barrido, 'segmentos': segmentos, 'puntos': puntos,
        'varianza_pca': [round(float(v), 3) for v in pca.explained_variance_ratio_],
    }
    return resultado, f[['cliente_id', 'segmento']]


# ----------------------------------------------------------------------------
# Modelo 2: Clasificación - abandono de clientes
# ----------------------------------------------------------------------------
def _metricas(y, prob, umbral=0.5):
    pred = (prob >= umbral).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        'accuracy': round(float(accuracy_score(y, pred)), 4),
        'precision': round(float(precision_score(y, pred, zero_division=0)), 4),
        'recall': round(float(recall_score(y, pred, zero_division=0)), 4),
        'f1': round(float(f1_score(y, pred, zero_division=0)), 4),
        'roc_auc': round(float(roc_auc_score(y, prob)), 4),
        'pr_auc': round(float(average_precision_score(y, prob)), 4),
        'matriz': [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def entrenar_abandono(clientes, aten, as_of):
    corte = as_of - timedelta(days=HORIZONTE_DIAS)
    f = construir_features(clientes, aten, corte)
    if f.empty:
        raise ValueError('No hay historial suficiente para entrenar el modelo de abandono.')
    regresan = set(aten[(aten['fecha'] > corte) & (aten['fecha'] <= as_of)]['cliente_id'])
    f['abandono'] = (~f['cliente_id'].isin(regresan)).astype(int)     # 1 = no volvió en 60 días
    vc = f['abandono'].value_counts()
    if len(vc) < 2 or vc.min() < 20:
        raise ValueError('Datos insuficientes: se necesitan al menos 20 clientes de cada clase (abandona / regresa).')

    X, y = f[COLS_NUM + COLS_BIN + COLS_CAT], f['abandono']
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=SEMILLA)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEMILLA)

    candidatos = {
        'Regresión logística': (
            Pipeline([('pre', preprocesador(True)),
                      ('m', LogisticRegression(max_iter=2000, class_weight='balanced'))]),
            {'m__C': [0.01, 0.1, 1, 10]}),
        'Árbol de decisión': (
            Pipeline([('pre', preprocesador(False)),
                      ('m', DecisionTreeClassifier(class_weight='balanced', random_state=SEMILLA))]),
            {'m__max_depth': [3, 4, 5, 6], 'm__min_samples_leaf': [5, 10, 20]}),
        'Random Forest': (
            Pipeline([('pre', preprocesador(False)),
                      ('m', RandomForestClassifier(n_estimators=200, class_weight='balanced',
                                                   random_state=SEMILLA, n_jobs=-1))]),
            {'m__max_depth': [3, 5, 8], 'm__min_samples_leaf': [3, 8],
             'm__max_features': ['sqrt', 0.5]}),
    }
    comparacion, mejores = [], {}
    for nombre, (pipe, grid) in candidatos.items():
        gs = GridSearchCV(pipe, grid, cv=cv, scoring={'roc_auc': 'roc_auc', 'f1': 'f1'},
                          refit='roc_auc', n_jobs=-1)
        gs.fit(X_tr, y_tr)
        p_te = gs.best_estimator_.predict_proba(X_te)[:, 1]
        i = gs.best_index_
        mejores[nombre] = (gs.best_estimator_, p_te)
        comparacion.append({
            'modelo': nombre, 'parametros': {k.replace('m__', ''): v for k, v in gs.best_params_.items()},
            'cv_auc': round(float(gs.cv_results_['mean_test_roc_auc'][i]), 4),
            'cv_auc_std': round(float(gs.cv_results_['std_test_roc_auc'][i]), 4),
            'cv_f1': round(float(gs.cv_results_['mean_test_f1'][i]), 4),
            'test_auc': round(float(roc_auc_score(y_te, p_te)), 4),
            'test_f1': round(float(f1_score(y_te, (p_te >= .5).astype(int))), 4),
            'combinaciones': int(len(gs.cv_results_['params'])),
        })
    mejor_nombre = max(comparacion, key=lambda r: r['cv_auc'])['modelo']      # elegido por CV, no por test
    modelo, p_te = mejores[mejor_nombre]
    p_tr = modelo.predict_proba(X_tr)[:, 1]

    fpr, tpr, _ = roc_curve(y_te, p_te)
    paso = max(1, len(fpr) // 60)
    imp = permutation_importance(modelo, X_te, y_te, scoring='roc_auc', n_repeats=15,
                                 random_state=SEMILLA, n_jobs=-1)
    importancias = sorted(
        [{'variable': c, 'etiqueta': ETIQUETAS[c], 'importancia': round(float(m), 4), 'desv': round(float(s), 4)}
         for c, m, s in zip(X.columns, imp.importances_mean, imp.importances_std)],
        key=lambda d: -d['importancia'])[:10]

    m_te = _metricas(y_te, p_te)
    resultado = {
        'horizonte_dias': HORIZONTE_DIAS, 'fecha_corte': str(corte.date()), 'fecha_fin': str(as_of.date()),
        'definicion': (f'Abandono = el cliente NO registra ninguna atención en los {HORIZONTE_DIAS} días posteriores '
                       f'al corte ({corte.date()}). Las variables se calculan solo con datos hasta el corte.'),
        'n_total': int(len(f)), 'n_train': int(len(X_tr)), 'n_test': int(len(X_te)),
        'pct_abandono': round(100 * float(y.mean()), 1),
        'validacion': 'Hold-out estratificado 75/25 + validación cruzada estratificada de 5 folds con GridSearchCV (métrica: ROC-AUC).',
        'comparacion': comparacion, 'mejor_modelo': mejor_nombre,
        'metricas_test': m_te,
        'auc_train': round(float(roc_auc_score(y_tr, p_tr)), 4),
        'baseline_accuracy': round(float(max(y_te.mean(), 1 - y_te.mean())), 4),
        'roc': {'fpr': [round(float(v), 4) for v in fpr[::paso]], 'tpr': [round(float(v), 4) for v in tpr[::paso]]},
        'importancias': importancias,
    }
    return resultado, modelo


def puntuar_riesgo(modelo, clientes, aten, as_of, seg_df):
    """Aplica el modelo entrenado a TODOS los clientes con su estado actual (as_of)."""
    f = construir_features(clientes, aten, as_of)
    f['prob_abandono'] = modelo.predict_proba(f[COLS_NUM + COLS_BIN + COLS_CAT])[:, 1]
    f = f.merge(seg_df, on='cliente_id', how='left')
    lista = []
    for _, r in f.sort_values('prob_abandono', ascending=False).iterrows():
        p = float(r['prob_abandono'])
        prox = None
        if not pd.isna(r['intervalo_prom']):
            prox = str((r['ultima'] + timedelta(days=float(r['intervalo_prom']))).date())
        lista.append({
            'id': int(r['cliente_id']), 'cliente': r['cliente'], 'telefono': r['telefono'],
            'prob': round(p, 3), 'recencia': int(r['recencia_dias']), 'visitas': int(r['n_visitas']),
            'gasto': round(float(r['monto_total']), 2), 'segmento': r['segmento'],
            'ultima_visita': str(r['ultima'].date()), 'proxima_estimada': prox,
            'servicio_fav': r['servicio_fav'],
        })
    return lista


# ----------------------------------------------------------------------------
# Modelo 3: Reglas de asociación (Apriori)
# ----------------------------------------------------------------------------
def reglas_asociacion(aten, min_support=0.08, min_conf=0.40):
    canastas = aten.groupby('cliente_id')['servicio'].agg(lambda s: sorted(set(s)))
    canastas = canastas[canastas.apply(len) >= 2]
    if len(canastas) < 30:
        return {'n_canastas': int(len(canastas)), 'reglas': [], 'min_support': min_support, 'min_confianza': min_conf}
    items = sorted({i for c in canastas for i in c})
    M = pd.DataFrame([{i: (i in c) for i in items} for c in canastas])
    freq = apriori(M, min_support=min_support, use_colnames=True)
    reglas = []
    if len(freq) and freq['itemsets'].apply(len).max() >= 2:
        r = association_rules(freq, metric='confidence', min_threshold=min_conf)
        r = r[r['lift'] > 1.05].sort_values(['lift', 'confidence'], ascending=False).head(15)
        for _, x in r.iterrows():
            reglas.append({
                'si': sorted(x['antecedents']), 'entonces': sorted(x['consequents']),
                'soporte': round(float(x['support']), 3), 'confianza': round(float(x['confidence']), 3),
                'lift': round(float(x['lift']), 3)})
    return {'n_canastas': int(len(canastas)), 'min_support': min_support, 'min_confianza': min_conf,
            'itemsets': int(len(freq)), 'reglas': reglas}


# ----------------------------------------------------------------------------
# Análisis exploratorio / tendencias (estadística descriptiva)
# ----------------------------------------------------------------------------
def tendencias(clientes, aten):
    a = aten.copy()
    a['mes'] = a['fecha'].dt.to_period('M').astype(str)
    m = a.groupby('mes').agg(visitas=('id', 'count'), ingresos=('precio', 'sum')).reset_index()
    dias = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
    d = a.groupby(a['fecha'].dt.weekday).size().reindex(range(7), fill_value=0)
    s = a.groupby('servicio').agg(visitas=('id', 'count'), ingresos=('precio', 'sum')).sort_values('visitas', ascending=False)
    b = a.groupby('barbero').agg(visitas=('id', 'count'), ingresos=('precio', 'sum')).sort_values('visitas', ascending=False)
    return {
        'mensual': [{'mes': r.mes, 'visitas': int(r.visitas), 'ingresos': round(float(r.ingresos), 2)} for r in m.itertuples()],
        'dia_semana': [{'dia': dias[i], 'visitas': int(v)} for i, v in d.items()],
        'servicios': [{'servicio': i, 'visitas': int(r.visitas), 'ingresos': round(float(r.ingresos), 2)} for i, r in s.iterrows()],
        'barberos': [{'barbero': i, 'visitas': int(r.visitas), 'ingresos': round(float(r.ingresos), 2)} for i, r in b.iterrows()],
    }


# ----------------------------------------------------------------------------
# Orquestador
# ----------------------------------------------------------------------------
def ejecutar_todo():
    t0 = datetime.now()
    huella = huella_bd()
    clientes, aten = cargar_datos()
    as_of = aten['fecha'].max()

    f_hoy = construir_features(clientes, aten, as_of)
    etl = informe_etl(f_hoy)
    seg, seg_df = segmentar(f_hoy)
    ab, modelo = entrenar_abandono(clientes, aten, as_of)
    riesgo = puntuar_riesgo(modelo, clientes, aten, as_of, seg_df)
    reglas = reglas_asociacion(aten)

    return {
        'generado_en': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'segundos': round((datetime.now() - t0).total_seconds(), 1),
        'huella': huella, 'fecha_referencia': str(as_of.date()),
        'resumen': {
            'clientes_total': int(len(clientes)),
            'clientes_con_historial': int(len(f_hoy)),
            'clientes_sin_atenciones': int(len(clientes) - len(f_hoy)),
            'atenciones': int(len(aten)), 'ingresos_total': round(float(aten['precio'].sum()), 2),
            'ticket_promedio': round(float(aten['precio'].mean()), 2),
        },
        'etl': etl, 'segmentacion': seg, 'abandono': ab, 'riesgo': riesgo,
        'reglas': reglas, 'tendencias': tendencias(clientes, aten),
    }


if __name__ == '__main__':
    import json
    r = ejecutar_todo()
    print(json.dumps({k: r[k] for k in ('segundos', 'resumen')}, indent=1))
    print('K =', r['segmentacion']['k'], 'silueta', r['segmentacion']['silueta'])
    for s in r['segmentacion']['segmentos']:
        print(' ', s['nombre'], s['clientes'], s['recencia_dias'], s['n_visitas'], s['monto_total'])
    a = r['abandono']
    print('abandono %', a['pct_abandono'], 'mejor', a['mejor_modelo'], a['metricas_test'], 'auc_train', a['auc_train'])
    for c in a['comparacion']:
        print(' ', c)
    print(a['importancias'][:5])
    print(len(r['reglas']['reglas']), r['reglas']['reglas'][:3])
