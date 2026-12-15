"""CP5 U12: regenerarea datelor exploratorului si interpretarea CP4.
Rulare: python -X utf8 CP5_pregatire.py
"""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parent
os.environ.setdefault('NUMBA_CACHE_DIR',str(ROOT/'.numba_cache'))
os.environ.setdefault('LOKY_MAX_CPU_COUNT','1')
import math,json,hashlib,warnings
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import silhouette_score,pairwise_distances
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
import umap
PM='RNMCA | PM2.5 mediu (\u00b5g/m\u00b3)'
TEMP='Open-Meteo | Temperatura medie (\u00b0C)'
WIND='Open-Meteo | Vant mediu (km/h)'
FEATURES=[PM,TEMP,WIND]
SETS={'RNMCA':[PM],'OpenMeteo':[TEMP,WIND],'Combinate':FEATURES}
PERIODS=['Noapte','Dimineata','Dupa-amiaza','Seara']
SEASONS=['Primavara','Vara','Toamna','Iarna']


def load_data():
    raw = pd.read_excel(ROOT / 'date' / 'CP2_matrice.xlsx', sheet_name='Matrice_CP2', engine='openpyxl')
    required = FEATURES + ['Statie', 'Data', 'Interval 6h', 'Anotimp', 'Status interval']
    if not set(required).issubset(raw.columns):
        raise ValueError('Coloanele asteptate lipsesc: ' + str(set(required) - set(raw.columns)))
    data = raw.copy()
    data['Data'] = pd.to_datetime(data['Data'], errors='raise')
    for col in FEATURES:
        data[col] = pd.to_numeric(data[col], errors='coerce')
    complete = data['Status interval'].astype(str).str.strip().str.casefold().eq('complet')
    valid = np.isfinite(data[FEATURES].to_numpy()).all(axis=1)
    data = data.loc[complete & valid].sort_values(['Data', 'Statie', 'Interval 6h']).reset_index(drop=True)
    if data[required].isna().any().any() or data.duplicated(['Statie', 'Data', 'Interval 6h']).any():
        raise ValueError('Metadate lipsa sau identificatori duplicati.')
    if set(data.Statie) != {'B-12', 'B-14', 'B-21', 'B-26'}:
        raise ValueError('Statii neasteptate.')
    data.insert(0, 'observatie_id', np.arange(len(data)))
    return raw, data


def fit_kmeans(z, k, seed=42):
    return KMeans(n_clusters=k, n_init=10, max_iter=300, random_state=seed).fit(z)


def canonical_labels(model, raw_values):
    """Numerele grupurilor se ordoneaza descriptiv dupa PM2.5, temperatura, vant."""
    labels = model.labels_
    means = [tuple(raw_values[labels == k].mean(axis=0)) for k in range(model.n_clusters)]
    order = sorted(range(model.n_clusters), key=lambda k: means[k])
    mapping = {old: new for new, old in enumerate(order)}
    return np.array([mapping[int(k)] for k in labels]), mapping


def safe_silhouette(distances, labels):
    if not 1 < len(np.unique(labels)) < len(labels):
        return float('nan')
    return float(silhouette_score(distances, labels, metric='precomputed'))


def anomalies(z):
    model = IsolationForest(n_estimators=300, contamination='auto', random_state=42, n_jobs=1).fit(z)
    score = -model.score_samples(z)
    # Prag percentile, nu o rata de anomalii descoperita automat.
    threshold = float(np.quantile(score, .99))
    return score, score > threshold, threshold


def profile(data, labels, name, method):
    records = []
    for group in np.unique(labels):
        subset = data.loc[labels == group]
        row = dict(set=name, metoda=method, grup=int(group+1), n=len(subset), procent=100*len(subset)/len(data))
        for col, short in zip(FEATURES, ['PM25', 'temperatura', 'vant']):
            row[short+'_medie'] = float(subset[col].mean())
            row[short+'_mediana'] = float(subset[col].median())
            row[short+'_p10'] = float(subset[col].quantile(.1))
            row[short+'_p90'] = float(subset[col].quantile(.9))
        records.append(row)
    return records


def build_analysis(data):
    """Reface modelele seed42 de la CP4; filtrarea ulterioara nu le reajusteaza."""
    ix=np.sort(np.random.default_rng(42).choice(len(data),min(1000,len(data)),replace=False))
    original=data[FEATURES].to_numpy()
    profiles,components,models,warning_rows=[],[],{},[]
    stations=sorted(data.Statie.unique().tolist())
    for name,cols in SETS.items():
        x=StandardScaler().fit_transform(data[cols])
        pca=PCA(n_components=min(2,len(cols)),svd_solver='full')
        projected=pca.fit_transform(x)
        component_info=[]
        for pc in range(projected.shape[1]):
            info=[]
            for j,col in enumerate(cols):
                corr=float(np.corrcoef(x[:,j],projected[:,pc])[0,1])
                rec=dict(sursa=name,componenta=f'PC{pc+1}',variabila=col,
                         coeficient=float(pca.components_[pc,j]),corelatie=corr,
                         varianta_explicata=float(pca.explained_variance_ratio_[pc]))
                components.append(rec); info.append(rec)
            component_info.append(info)
        for method in ['PCA','UMAP']:
            print(f'CP5: {name} / {method}',flush=True)
            if method=='PCA':
                z=projected
            else:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter('always')
                    z=umap.UMAP(n_components=min(2,len(cols)),n_neighbors=15,min_dist=.1,
                                metric='euclidean',random_state=42,n_jobs=1,
                                compatibility_layout=True).fit_transform(x)
                warning_rows.extend(dict(sursa=name,metoda=method,mesaj=str(w.message)) for w in caught)
            dist=pairwise_distances(z[ix]); np.fill_diagonal(dist,0)
            options=[]
            for k in range(2,7):
                model=fit_kmeans(z,k)
                if np.bincount(model.labels_).min()>=math.ceil(.01*len(data)):
                    options.append((safe_silhouette(dist,model.labels_[ix]),k,model))
            sil,k,model=max(options,key=lambda row:(row[0],-row[1]))
            lab,_=canonical_labels(model,original)
            score,flags,threshold=anomalies(z)
            profiles.extend(profile(data,lab,name,method))
            if z.shape[1]==1:
                xy=np.column_stack([z[:,0],np.zeros(len(z))])
            else:
                xy=z
            models[f'{name}:{method}']=dict(k=int(k),dimensions=int(z.shape[1]),
                features=cols,coordinates=np.round(xy,6).tolist(),groups=(lab+1).tolist(),
                outliers=flags.astype(int).tolist(),silhouette=float(sil),
                anomaly_threshold=float(threshold),
                pca=component_info if method=='PCA' else None)
    rows=[]
    for _,r in data.iterrows():
        rows.append([r.Data.strftime('%Y-%m-%d'),stations.index(r.Statie),PERIODS.index(r['Interval 6h']),
                     SEASONS.index(r.Anotimp),float(r[PM]),float(r[TEMP]),float(r[WIND])])
    payload=dict(meta=dict(n=len(data),start=data.Data.min().strftime('%Y-%m-%d'),end=data.Data.max().strftime('%Y-%m-%d'),
                  stations=stations,periods=PERIODS,seasons=SEASONS,seed=42,
                  repo='https://github.com/LitaAna/Proiect_MEDE',
                  sha256=hashlib.sha256((ROOT/'date'/'CP2_matrice.xlsx').read_bytes()).hexdigest(),
                  warnings=warning_rows),rows=rows,models=models)
    return payload,pd.DataFrame(profiles),pd.DataFrame(components)


def temporal_patterns(data):
    """Statistici descriptive pe statiile, anotimpurile si intervalele CP0."""
    records=[]
    for field in ['Statie','Anotimp','Interval 6h']:
        for value,g in data.groupby(field,sort=False):
            records.append(dict(dimensiune=field,categorie=value,n=len(g),
                PM25_medie=float(g[PM].mean()),PM25_mediana=float(g[PM].median()),
                PM25_p10=float(g[PM].quantile(.1)),PM25_p90=float(g[PM].quantile(.9)),
                temperatura_medie=float(g[TEMP].mean()),vant_mediu=float(g[WIND].mean())))
    return pd.DataFrame(records)


def write_outputs(data,payload,profiles,components):
    out=ROOT/'CP5_rezultate'; out.mkdir(exist_ok=True)
    app=ROOT/'explorator'; app.mkdir(exist_ok=True)
    # Script local: aplicatia functioneaza si prin dublu clic, fara CDN/server.
    (app/'date_explorator.js').write_text('window.CP5_DATA = '+json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';\n',encoding='utf-8')
    profiles.to_csv(out/'profil_grupuri.csv',index=False,encoding='utf-8-sig')
    components.to_csv(out/'componente_PCA.csv',index=False,encoding='utf-8-sig')
    patterns=temporal_patterns(data)
    patterns.to_csv(out/'comparatii_CP0.csv',index=False,encoding='utf-8-sig')
    lines=['# CP5 - Interpretare descriptiva','',f'Observatii complete: {len(data)}; perioada {payload["meta"]["start"]} - {payload["meta"]["end"]}.','',
           '## Intrebarea initiala: statii, anotimpuri si intervalele zilei']
    for field in ['Statie','Anotimp','Interval 6h']:
        part=patterns[patterns.dimensiune==field]
        low=part.loc[part.PM25_medie.idxmin()]; high=part.loc[part.PM25_medie.idxmax()]
        lines.append(f'{field}: media PM2.5 cea mai mare este {high.categorie} ({high.PM25_medie:.2f} µg/m³, n={high.n}); cea mai mica este {low.categorie} ({low.PM25_medie:.2f} µg/m³, n={low.n}).')
    lines+=['','## Grupuri combinate UMAP',profiles.query("set=='Combinate' and metoda=='UMAP'")[[ 'grup','n','PM25_medie','temperatura_medie','vant_medie']].to_string(index=False),
            '', '## Componente PCA','Coeficientii si corelatiile cu variabilele sunt in componente_PCA.csv. Semnul unei axe PCA este arbitrar. Axele UMAP nu au interpretare fizica directa.',
            '', '## Limite','Asocieri descriptive, fara cauzalitate sau validare predictiva. Anotimpurile au acoperire temporala inegala; observatiile sunt dependente in timp si intre statii. Mediile pe intervale de 6 ore nu sunt medii zilnice validate pentru comparatii legale. Grupurile si candidatii anomalii sunt conditionati de algoritm si prag. Filtrele nu reajusteaza modelele.']
    (out/'rezumat_CP5.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return patterns


def main():
    with threadpool_limits(limits=1):
        raw,data=load_data()
        payload,profiles,components=build_analysis(data)
        patterns=write_outputs(data,payload,profiles,components)
    print(patterns.to_string(index=False),flush=True)
    print('Datele exploratorului si rezultatele CP5 au fost generate.',flush=True)


if __name__=='__main__':
    main()
