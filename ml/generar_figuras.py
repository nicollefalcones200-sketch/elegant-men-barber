"""Ejecuta todo el pipeline y guarda resultados + figuras para el informe técnico.
Uso: python ml/generar_figuras.py   ->  docs/resultados_modelos.json  y  docs/figuras/*.png"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pipeline as P

AQUI = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(AQUI, '..', 'docs')
FIG = os.path.join(DOCS, 'figuras')
os.makedirs(FIG, exist_ok=True)
OR, TE, RO = '#b8901a', '#2a9d8f', '#d1495b'
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})

r = P.ejecutar_todo()
with open(os.path.join(DOCS, 'resultados_modelos.json'), 'w', encoding='utf-8') as fh:
    json.dump({k: v for k, v in r.items() if k not in ('riesgo',)}, fh, ensure_ascii=False, indent=1, default=float)

clientes, aten = P.cargar_datos()
as_of = aten['fecha'].max()
f = P.construir_features(clientes, aten, as_of)

# 1. Tendencia mensual
t = r['tendencias']['mensual']
fig, ax = plt.subplots(figsize=(7.5, 3.4))
ax.bar([m['mes'] for m in t], [m['visitas'] for m in t], color=TE, alpha=.7)
ax.set_ylabel('Visitas'); ax.tick_params(axis='x', rotation=70)
ax2 = ax.twinx(); ax2.plot([m['mes'] for m in t], [m['ingresos'] for m in t], color=OR, marker='o', ms=3)
ax2.set_ylabel('Ingresos ($)'); ax.set_title('Visitas e ingresos por mes')
fig.tight_layout(); fig.savefig(f'{FIG}/fig1_tendencia.png', dpi=170); plt.close(fig)

# 2. Outliers antes/después del recorte IQR
cols = ['n_visitas', 'monto_total', 'recencia_dias', 'intervalo_prom']
clip = P.IQRClipper(3.0).fit(f[cols].fillna(f[cols].median()))
despues = clip.transform(f[cols].fillna(f[cols].median()))
fig, axs = plt.subplots(1, 4, figsize=(9, 3.2))
for i, c in enumerate(cols):
    axs[i].boxplot([f[c].dropna(), despues[:, i]], tick_labels=['Antes', 'Después'], patch_artist=True,
                   boxprops=dict(facecolor='#e8d9a0'), medianprops=dict(color='k'))
    axs[i].set_title(P.ETIQUETAS[c].split(' (')[0], fontsize=8)
fig.suptitle('Detección y recorte de outliers (IQR × 3)', fontsize=10)
fig.tight_layout(); fig.savefig(f'{FIG}/fig2_outliers.png', dpi=170); plt.close(fig)

# 3. Silueta / codo
s = r['segmentacion']
fig, axs = plt.subplots(1, 2, figsize=(8, 3))
ks = [b['k'] for b in s['barrido_k']]
axs[0].plot(ks, [b['inercia'] for b in s['barrido_k']], marker='o', color=OR); axs[0].set_title('Método del codo'); axs[0].set_xlabel('K'); axs[0].set_ylabel('Inercia')
axs[1].plot(ks, [b['silueta'] for b in s['barrido_k']], marker='o', color=TE); axs[1].axvline(s['k'], ls='--', color='gray')
axs[1].set_title('Coeficiente de silueta'); axs[1].set_xlabel('K')
fig.tight_layout(); fig.savefig(f'{FIG}/fig3_seleccion_k.png', dpi=170); plt.close(fig)

# 4. PCA de segmentos
col = {'Leales VIP': OR, 'Regulares': TE, 'En riesgo': '#f4a259', 'Perdidos': RO}
fig, ax = plt.subplots(figsize=(6.2, 4))
for n in [x['nombre'] for x in s['segmentos']]:
    pts = [p for p in s['puntos'] if p['s'] == n]
    ax.scatter([p['x'] for p in pts], [p['y'] for p in pts], s=10, label=n, color=col.get(n.split(' (')[0], 'gray'), alpha=.75)
ax.set_xlabel('Componente 1'); ax.set_ylabel('Componente 2'); ax.legend(frameon=False, fontsize=8)
ax.set_title(f'Segmentos de clientes (K={s["k"]}, silueta={s["silueta"]})')
fig.tight_layout(); fig.savefig(f'{FIG}/fig4_segmentos.png', dpi=170); plt.close(fig)

# 5. Matriz de confusión + ROC + importancias
a = r['abandono']; m = a['metricas_test']
fig, axs = plt.subplots(1, 3, figsize=(11, 3.4))
M = np.array(m['matriz']); axs[0].imshow(M, cmap='YlGnBu')
for i in range(2):
    for j in range(2): axs[0].text(j, i, M[i, j], ha='center', va='center', fontsize=14, color='white' if M[i, j] > M.max() / 2 else 'black')
axs[0].set_xticks([0, 1]); axs[0].set_xticklabels(['Regresa', 'Abandona']); axs[0].set_yticks([0, 1]); axs[0].set_yticklabels(['Regresa', 'Abandona'])
axs[0].set_xlabel('Predicho'); axs[0].set_ylabel('Real'); axs[0].set_title('Matriz de confusión (test)')
axs[1].plot(a['roc']['fpr'], a['roc']['tpr'], color=OR, lw=2, label=f'AUC = {m["roc_auc"]:.3f}')
axs[1].plot([0, 1], [0, 1], '--', color='gray'); axs[1].set_xlabel('FPR'); axs[1].set_ylabel('TPR'); axs[1].legend(frameon=False); axs[1].set_title('Curva ROC')
imp = a['importancias'][:8][::-1]
axs[2].barh([i['etiqueta'] for i in imp], [i['importancia'] for i in imp], color=TE); axs[2].set_title('Importancia por permutación'); axs[2].tick_params(axis='y', labelsize=7)
fig.tight_layout(); fig.savefig(f'{FIG}/fig5_clasificacion.png', dpi=170); plt.close(fig)
print('OK figuras y resultados en', os.path.normpath(DOCS))
