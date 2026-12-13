"""
Analyses complementaires v3 — OULAD PFA
1. Ablation des variables sensibles (genre, age, IMD, region, education)
2. Intervalles de confiance bootstrap (AUC, lift top-10%)
3. Lift heuristique comparatif a 5%, 10%, 20%

Regle : aucun chiffre invente. Tout sort de ce script.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import LabelEncoder

RACINE = Path(__file__).resolve().parents[2]
DATA = RACINE / "backend" / "data"
ARTIFACTS = RACINE / "backend" / "ml" / "artifacts"
METRICS_PATH = RACINE / "backend" / "ml" / "metrics.json"

GRAINE = 42
N_BOOTSTRAP = 1000

# ------------------------------------------------------------------
# 0. Chargement et preparation des donnees (meme pipeline que train)
# ------------------------------------------------------------------
def charger_donnees():
    fr = pd.read_csv(DATA / "fact_resultat.csv")
    ae = pd.read_csv(DATA / "agg_engagement_semaine.csv")
    fe = pd.read_csv(DATA / "fact_evaluation.csv")

    SEMAINE_MAX = 4
    JR_MAX = 28

    ae_f = ae[ae["semaine"] <= SEMAINE_MAX].copy()
    ae_agg = ae_f.groupby(["id_etudiant", "id_module_presentation"]).agg(
        total_clics_total=("total_clics", "sum"),
        nb_semaines_actives=("semaine", "nunique"),
        nb_ressources_total=("nb_ressources_distinctes", "sum"),
    ).reset_index()

    fe_f = fe[fe["jour_soumission"] <= JR_MAX].copy()
    fe_f["score_num"] = pd.to_numeric(fe_f["score"], errors="coerce")
    eval_agg = fe_f.groupby(["id_etudiant", "id_module_presentation"]).agg(
        score_moyen=("score_num", "mean"),
        n_evaluations=("id_fait_evaluation", "count"),
        taux_retard=("en_retard", "mean"),
    ).reset_index()

    df = fr.merge(ae_agg, on=["id_etudiant", "id_module_presentation"], how="left")
    df = df.merge(eval_agg, on=["id_etudiant", "id_module_presentation"], how="left")

    df["score_moyen"] = df["score_moyen"].fillna(0.0)
    df["n_evaluations"] = df["n_evaluations"].fillna(0)
    df["taux_retard"] = df["taux_retard"].fillna(0.0)
    df["total_clics_total"] = df["total_clics_total"].fillna(0)
    df["nb_semaines_actives"] = df["nb_semaines_actives"].fillna(0)
    df["nb_ressources_total"] = df["nb_ressources_total"].fillna(0)

    df["a_abandonne"] = (df["resultat_final"] == "Withdrawn").astype(int)
    return df


VARS_SENSIBLES = ["genre", "age_band", "imd_band", "region", "highest_education"]

CAT_FEATURES = [
    "genre", "region", "highest_education", "imd_band", "age_band",
    "id_module_presentation",
]
NUM_FEATURES = [
    "nb_tentatives_precedentes", "credits_etudies",
    "total_clics_total", "nb_semaines_actives", "nb_ressources_total",
    "score_moyen", "n_evaluations", "taux_retard",
]


def encoder_features(df: pd.DataFrame, cat_cols: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in cat_cols:
        if col in df.columns:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col].astype(str))
    return df


def construire_features(df: pd.DataFrame, exclure: list[str] = None) -> tuple:
    exclure = exclure or []
    cat_cols = [c for c in CAT_FEATURES if c in df.columns and c not in exclure]
    num_cols = [c for c in NUM_FEATURES if c in df.columns and c not in exclure]
    df_enc = encoder_features(df, cat_cols)
    feature_cols = cat_cols + num_cols
    X = df_enc[feature_cols].values
    y = df["a_abandonne"].values
    groups = df["id_etudiant"].values
    return X, y, groups


def split_aleatoire(X, y, groups):
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
    for train_idx, test_idx in gss.split(X, y, groups):
        return X[train_idx], X[test_idx], y[train_idx], y[test_idx]


def entrainer_gb(X_train, y_train) -> GradientBoostingClassifier:
    gb = GradientBoostingClassifier(
        n_estimators=200, max_depth=4, learning_rate=0.05,
        subsample=0.8, random_state=GRAINE,
    )
    gb.fit(X_train, y_train)
    return gb


def lift_top_k(y_true, proba, k_pct):
    n = len(y_true)
    k = max(1, int(n * k_pct / 100))
    idx = np.argsort(proba)[::-1][:k]
    taux_base = y_true.mean()
    precision_k = y_true[idx].mean()
    return precision_k / taux_base if taux_base > 0 else 0.0


# ------------------------------------------------------------------
# 1. Ablation
# ------------------------------------------------------------------
def run_ablation(df):
    print("\n=== 1. Ablation des variables sensibles ===")
    resultats = {}

    # Modele de reference (toutes variables)
    X, y, groups = construire_features(df)
    X_tr, X_te, y_tr, y_te = split_aleatoire(X, y, groups)
    gb_ref = entrainer_gb(X_tr, y_tr)
    prob_ref = gb_ref.predict_proba(X_te)[:, 1]
    auc_ref = roc_auc_score(y_te, prob_ref)
    lift_ref = lift_top_k(y_te, prob_ref, 10)
    resultats["reference"] = {
        "variables_exclues": [],
        "auc": round(auc_ref, 4),
        "lift_top10pct": round(lift_ref, 4),
        "delta_auc": 0.0,
    }
    print(f"  Reference (toutes vars): AUC={auc_ref:.4f} | Lift10%={lift_ref:.4f}")

    # Ablation une variable a la fois
    for var in VARS_SENSIBLES:
        if var not in df.columns:
            print(f"  [{var}] absent du jeu de donnees — ignore")
            continue
        X_a, y_a, groups_a = construire_features(df, exclure=[var])
        X_tr_a, X_te_a, y_tr_a, y_te_a = split_aleatoire(X_a, y_a, groups_a)
        gb_a = entrainer_gb(X_tr_a, y_tr_a)
        prob_a = gb_a.predict_proba(X_te_a)[:, 1]
        auc_a = roc_auc_score(y_te_a, prob_a)
        lift_a = lift_top_k(y_te_a, prob_a, 10)
        delta = round(auc_ref - auc_a, 4)
        resultats[f"sans_{var}"] = {
            "variables_exclues": [var],
            "auc": round(auc_a, 4),
            "lift_top10pct": round(lift_a, 4),
            "delta_auc_vs_reference": delta,
        }
        print(f"  Sans {var:20s}: AUC={auc_a:.4f} | Lift10%={lift_a:.4f} | ΔAUC={delta:+.4f}")

    # Ablation de toutes les vars sensibles en meme temps
    X_all, y_all, groups_all = construire_features(df, exclure=VARS_SENSIBLES)
    X_tr_all, X_te_all, y_tr_all, y_te_all = split_aleatoire(X_all, y_all, groups_all)
    gb_all = entrainer_gb(X_tr_all, y_tr_all)
    prob_all = gb_all.predict_proba(X_te_all)[:, 1]
    auc_all = roc_auc_score(y_te_all, prob_all)
    lift_all = lift_top_k(y_te_all, prob_all, 10)
    delta_all = round(auc_ref - auc_all, 4)
    resultats["sans_toutes_variables_sensibles"] = {
        "variables_exclues": VARS_SENSIBLES,
        "auc": round(auc_all, 4),
        "lift_top10pct": round(lift_all, 4),
        "delta_auc_vs_reference": delta_all,
    }
    print(f"  Sans TOUTES sensibles    : AUC={auc_all:.4f} | Lift10%={lift_all:.4f} | ΔAUC={delta_all:+.4f}")

    return resultats


# ------------------------------------------------------------------
# 2. Bootstrap CI
# ------------------------------------------------------------------
def run_bootstrap(df):
    print("\n=== 2. Bootstrap CI (AUC et Lift top-10%) ===")
    X, y, groups = construire_features(df)
    X_tr, X_te, y_tr, y_te = split_aleatoire(X, y, groups)
    gb = entrainer_gb(X_tr, y_tr)
    prob_te = gb.predict_proba(X_te)[:, 1]

    rng = np.random.RandomState(GRAINE)
    auc_boots = []
    lift_boots = []
    n_te = len(y_te)
    for _ in range(N_BOOTSTRAP):
        idx = rng.choice(n_te, n_te, replace=True)
        y_b = y_te[idx]
        p_b = prob_te[idx]
        if y_b.sum() == 0 or y_b.sum() == len(y_b):
            continue
        auc_boots.append(roc_auc_score(y_b, p_b))
        lift_boots.append(lift_top_k(y_b, p_b, 10))

    auc_boots = np.array(auc_boots)
    lift_boots = np.array(lift_boots)
    auc_lo, auc_hi = np.percentile(auc_boots, [2.5, 97.5])
    lift_lo, lift_hi = np.percentile(lift_boots, [2.5, 97.5])

    print(f"  AUC  : mean={auc_boots.mean():.4f} | IC95%=[{auc_lo:.4f}, {auc_hi:.4f}]")
    print(f"  Lift : mean={lift_boots.mean():.4f} | IC95%=[{lift_lo:.4f}, {lift_hi:.4f}]")
    print(f"  Nombre de resamples valides : {len(auc_boots)} / {N_BOOTSTRAP}")

    return {
        "methode": "bootstrap_percentile",
        "n_resamples": N_BOOTSTRAP,
        "graine": GRAINE,
        "n_resamples_valides": len(auc_boots),
        "auc": {
            "mean": round(float(auc_boots.mean()), 4),
            "ic95_lower": round(float(auc_lo), 4),
            "ic95_upper": round(float(auc_hi), 4),
        },
        "lift_top10pct": {
            "mean": round(float(lift_boots.mean()), 4),
            "ic95_lower": round(float(lift_lo), 4),
            "ic95_upper": round(float(lift_hi), 4),
        },
    }


# ------------------------------------------------------------------
# 3. Lift heuristique comparatif
# ------------------------------------------------------------------
def run_lift_heuristique(df):
    """
    Heuristique : classer par score_moyen croissant (faible note = risque eleve).
    Comparaison avec Gradient Boosting sur meme split.
    """
    print("\n=== 3. Lift heuristique comparatif ===")
    X, y, groups = construire_features(df)
    X_tr, X_te, y_tr, y_te = split_aleatoire(X, y, groups)

    # Indices test
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
    for _, test_idx in gss.split(X, y, groups):
        pass

    df_te = df.iloc[test_idx].copy()
    # Score heuristique : 1 - score_moyen normalise (faible score = risque eleve)
    score_max = df_te["score_moyen"].max()
    if score_max > 0:
        heur_score = 1.0 - (df_te["score_moyen"] / score_max)
    else:
        heur_score = pd.Series(np.zeros(len(df_te)), index=df_te.index)
    heur_arr = heur_score.values
    y_te_arr = df_te["a_abandonne"].values

    gb = entrainer_gb(X_tr, y_tr)
    prob_gb = gb.predict_proba(X_te)[:, 1]

    resultats = {}
    for k in [5, 10, 20]:
        lift_gb = lift_top_k(y_te_arr, prob_gb, k)
        lift_heur = lift_top_k(y_te_arr, heur_arr, k)
        resultats[f"top_{k}pct"] = {
            "k_pct": k,
            "lift_gradient_boosting": round(lift_gb, 4),
            "lift_heuristique": round(lift_heur, 4),
            "gain_relatif_pct": round((lift_gb - lift_heur) / lift_heur * 100, 1) if lift_heur > 0 else None,
        }
        print(f"  Top {k:2d}% | GB={lift_gb:.4f} | Heuristique={lift_heur:.4f} | Gain={(lift_gb-lift_heur)/lift_heur*100:.1f}%")

    return resultats


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
def main():
    print("=== Analyses complementaires v3 — OULAD PFA ===")
    df = charger_donnees()
    print(f"Donnees chargees : {len(df)} inscriptions, {df['a_abandonne'].mean():.4f} taux abandon\n")

    ablation = run_ablation(df)
    bootstrap_ci = run_bootstrap(df)
    lift_heur = run_lift_heuristique(df)

    # Mise a jour de metrics.json
    with open(METRICS_PATH, encoding="utf-8") as f:
        m = json.load(f)

    m["ablation_variables_sensibles"] = ablation
    m["bootstrap_confidence_intervals"] = bootstrap_ci
    m["lift_heuristique_comparatif"] = lift_heur

    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, ensure_ascii=False)

    print("\n=== metrics.json mis a jour ===")
    print(f"  Ablation    : {len(ablation)} entrees")
    print(f"  Bootstrap   : AUC IC95% [{bootstrap_ci['auc']['ic95_lower']}, {bootstrap_ci['auc']['ic95_upper']}]")
    print(f"  Lift heur   : {len(lift_heur)} tranches")
    print("\n=== TERMINE ===")


if __name__ == "__main__":
    main()
