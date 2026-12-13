"""Validation rigoureuse du modele de prediction d'abandon (v2).

Priorite 1 du cahier des charges PFA :
  - Validation temporelle (train 2013 / test 2014)
  - Baselines (classe majoritaire, heuristique)
  - 3 algorithmes : LogReg, GradientBoosting, RandomForest
  - Fenetres d'alerte : semaines 2, 4, 6, 8
  - Metriques d'utilite : lift top 5 %, 10 %, 20 %
  - Calibration : Brier, courbe de calibration, recalibrage isotonique
  - Explicabilite : SHAP (ou importance par permutation) + raisons en francais
  - Equite : AUC/TPR/FPR/taux_signale par genre, handicap, IMD, age
  - Reproductibilite : graine 42, figures PNG, metrics.json complet

Usage : python backend/ml/train_dropout_model_v2.py
Sorties :
  backend/ml/artifacts/*.png
  backend/ml/metrics.json   (remplace l'ancien)
  backend/ml/model.joblib   (remplace l'ancien)
"""

from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.config import DATA_DIR, MODEL_PATH  # noqa: E402

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

GRAINE = 42

LIBELLES_FEATURES = {
    "nb_semaines_actives": "Semaines avec activité VLE (sem. 1-{})",
    "total_clics_total": "Total clics VLE (sem. 1-{})",
    "credits_etudies": "Crédits inscrits",
    "score_moyen": "Score moyen aux évaluations",
    "aucun_engagement": "Aucune activité VLE détectée",
    "aucune_soumission": "Aucune soumission d'évaluation",
    "taux_retard": "Proportion de soumissions en retard",
    "nb_soumissions": "Nombre de soumissions",
    "nb_tentatives_precedentes": "Tentatives antérieures",
    "highest_education_Lower Than A Level": "Niveau inférieur au baccalauréat",
    "highest_education_A Level or Equivalent": "Niveau bac ou équivalent",
    "genre_M": "Genre masculin",
    "genre_F": "Genre féminin",
    "imd_band_0-10%": "Tranche IMD 0-10 % (très défavorisée)",
    "imd_band_10-20": "Tranche IMD 10-20 %",
    "imd_band_20-30%": "Tranche IMD 20-30 %",
    "age_band_0-35": "Âge ≤ 35 ans",
    "age_band_35-55": "Âge 35-55 ans",
}

COLONNES_CAT = ["region", "highest_education", "imd_band", "age_band", "genre"]
COLONNES_NUM = [
    "nb_tentatives_precedentes", "credits_etudies",
    "total_clics_total", "nb_semaines_actives",
    "nb_soumissions", "score_moyen", "taux_retard",
]
COLONNES_BOOL = ["aucune_soumission", "aucun_engagement"]
COLONNES_INTERDITES = {"resultat_final", "a_abandonne", "jour_desinscription"}

COULEURS = {
    "majoritaire": "#aaaaaa",
    "heuristique": "#f4a261",
    "logreg": "#2a9d8f",
    "gb": "#264653",
    "rf": "#e76f51",
}


class _NpEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


# ---------------------------------------------------------------------------
# Chargement
# ---------------------------------------------------------------------------

def charger_csvs():
    dim_etudiant = pd.read_csv(DATA_DIR / "dim_etudiant.csv")
    dim_module = pd.read_csv(DATA_DIR / "dim_module.csv")
    fact_resultat = pd.read_csv(DATA_DIR / "fact_resultat.csv")
    fact_evaluation = pd.read_csv(DATA_DIR / "fact_evaluation.csv")
    agg_engagement = pd.read_csv(DATA_DIR / "agg_engagement_semaine.csv")
    return dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement


# ---------------------------------------------------------------------------
# Feature engineering avec fenetre configurable
# ---------------------------------------------------------------------------

def construire_inscriptions(dim_etudiant, dim_module, fact_resultat,
                             fact_evaluation, agg_engagement,
                             semaine_max=4, jour_max=28):
    eval_precoce = fact_evaluation[fact_evaluation["jour_soumission"] <= jour_max]
    eval_agg = (
        eval_precoce.groupby(["id_etudiant", "id_module_presentation"])
        .agg(nb_soumissions=("score", "size"),
             score_moyen=("score", "mean"),
             taux_retard=("en_retard", "mean"))
        .reset_index()
    )
    eng_precoce = agg_engagement[agg_engagement["semaine"] <= semaine_max]
    eng_agg = (
        eng_precoce.groupby(["id_etudiant", "id_module_presentation"])
        .agg(total_clics_total=("total_clics", "sum"),
             nb_semaines_actives=("semaine", "nunique"))
        .reset_index()
    )
    df = (
        fact_resultat
        .merge(dim_etudiant, on="id_etudiant", how="left")
        .merge(dim_module[["id_module_presentation", "code_module", "code_presentation", "annee"]],
               on="id_module_presentation", how="left")
        .merge(eval_agg, on=["id_etudiant", "id_module_presentation"], how="left")
        .merge(eng_agg, on=["id_etudiant", "id_module_presentation"], how="left")
    )
    return df


def construire_features(df, encoder_colonnes=None):
    d = df.copy()
    d["aucune_soumission"] = d["score_moyen"].isna()
    d["aucun_engagement"] = d["total_clics_total"].isna()
    for col in ("total_clics_total", "nb_semaines_actives", "nb_soumissions", "score_moyen", "taux_retard"):
        d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0)
    brut = d[COLONNES_CAT + COLONNES_NUM + COLONNES_BOOL]
    encoded = pd.get_dummies(brut, columns=COLONNES_CAT, dummy_na=True)
    if encoder_colonnes is not None:
        encoded = encoded.reindex(columns=encoder_colonnes, fill_value=0)
    y = d["a_abandonne"].astype(int)
    return encoded, y, encoded.columns.tolist()


# ---------------------------------------------------------------------------
# Heuristique (replication de app.risk)
# ---------------------------------------------------------------------------

def score_heuristique(df):
    rang = df.groupby("id_module_presentation")["total_clics_total"].rank(pct=True, na_option="bottom")
    risk_eng = 1.0 - rang.fillna(0.0)
    risk_eng = np.where(df["total_clics_total"].isna(), 1.0, risk_eng)
    taux_retard = pd.to_numeric(df["taux_retard"], errors="coerce").fillna(1.0)
    score_m = pd.to_numeric(df["score_moyen"], errors="coerce").fillna(0.0)
    risk_eval = np.where(df["score_moyen"].isna(), 1.0,
                         0.5 * taux_retard + 0.5 * (1.0 - score_m / 100.0))
    risk_att = (df["nb_tentatives_precedentes"].clip(lower=0) / 3.0).clip(upper=1.0)
    return np.clip(0.45 * risk_eng + 0.40 * risk_eval + 0.15 * risk_att, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Metriques
# ---------------------------------------------------------------------------

def evaluer_modele(nom, proba, y):
    pred = (proba >= 0.5).astype(int)
    return {
        "modele": nom,
        "auc": round(float(roc_auc_score(y, proba)), 4),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
        "rappel": round(float(recall_score(y, pred, zero_division=0)), 4),
        "brier": round(float(brier_score_loss(y, proba)), 4),
    }


def lift_top_k(proba, y, k):
    n = max(1, int(len(proba) * k))
    idx_top = np.argsort(proba)[::-1][:n]
    y_top = y[idx_top]
    taux_base = y.mean()
    precision_k = y_top.mean()
    rappel_k = y_top.sum() / max(1, y.sum())
    lift_k = precision_k / taux_base if taux_base > 0 else 0
    return {
        "k_pct": float(round(k * 100, 0)),
        "n_inscrits": int(n),
        "precision": round(float(precision_k), 4),
        "rappel": round(float(rappel_k), 4),
        "lift": round(float(lift_k), 4),
    }


def equite_par_groupe(proba, y, groupes):
    resultats = []
    for val in sorted(set(groupes)):
        masque = groupes == val
        if masque.sum() < 20:
            continue
        p_g = proba[masque]
        y_g = y[masque]
        pred_g = (p_g >= 0.5).astype(int)
        tp = int(((pred_g == 1) & (y_g == 1)).sum())
        fp = int(((pred_g == 1) & (y_g == 0)).sum())
        fn = int(((pred_g == 0) & (y_g == 1)).sum())
        tn = int(((pred_g == 0) & (y_g == 0)).sum())
        tpr = tp / max(1, tp + fn)
        fpr = fp / max(1, fp + tn)
        try:
            auc_g = float(roc_auc_score(y_g, p_g)) if len(np.unique(y_g)) > 1 else None
        except Exception:
            auc_g = None
        resultats.append({
            "groupe": str(val),
            "n": int(masque.sum()),
            "taux_abandon_reel": round(float(y_g.mean()), 4),
            "taux_signale_seuil_05": round(float((p_g >= 0.5).mean()), 4),
            "auc": round(auc_g, 4) if auc_g is not None else None,
            "tpr": round(float(tpr), 4),
            "fpr": round(float(fpr), 4),
        })
    return resultats


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def fig_roc(probas_dict, y, titre, fichier):
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="Aléatoire (AUC=0.50)")
    for nom, proba in probas_dict.items():
        if proba is None:
            continue
        try:
            fpr_v, tpr_v, _ = roc_curve(y, proba)
            auc_v = auc(fpr_v, tpr_v)
            key = nom.lower().replace(" ", "").replace("_", "")
            couleur = COULEURS.get(key)
            ax.plot(fpr_v, tpr_v, label=f"{nom} (AUC={auc_v:.4f})", color=couleur)
        except Exception:
            pass
    ax.set_xlabel("Taux de faux positifs")
    ax.set_ylabel("Taux de vrais positifs")
    ax.set_title(titre)
    ax.legend(loc="lower right", fontsize=8)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    fig.tight_layout()
    fig.savefig(ARTIFACTS_DIR / fichier, dpi=150)
    plt.close(fig)
    print(f"  Figure : {fichier}")


def fig_lift(proba, y, fichier):
    fractions = np.linspace(0.01, 1.0, 100)
    lifts = []
    taux_base = y.mean()
    idx_tri = np.argsort(proba)[::-1]
    for f in fractions:
        n = max(1, int(len(proba) * f))
        idx_top = idx_tri[:n]
        lifts.append(y[idx_top].mean() / taux_base if taux_base > 0 else 0)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(fractions * 100, lifts, color=COULEURS["gb"], lw=2, label="Gradient Boosting")
    ax.axhline(1.0, color="gray", linestyle="--", label="Aléatoire (lift=1)")
    for k in (0.05, 0.10, 0.20):
        n = max(1, int(len(proba) * k))
        l_k = y[idx_tri[:n]].mean() / taux_base if taux_base > 0 else 0
        ax.axvline(k * 100, color="#cccccc", linestyle=":")
        ax.annotate(f"Top {int(k*100)}%\nlift={l_k:.2f}", xy=(k * 100, l_k),
                    xytext=(k * 100 + 1.5, l_k + 0.1), fontsize=8)
    ax.set_xlabel("Pourcentage d'inscriptions contactées")
    ax.set_ylabel("Lift")
    ax.set_title("Courbe de lift — Gradient Boosting (split aléatoire)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ARTIFACTS_DIR / fichier, dpi=150)
    plt.close(fig)
    print(f"  Figure : {fichier}")


def fig_calibration(proba_avant, proba_apres, y, fichier):
    fig, ax = plt.subplots(figsize=(7, 6))
    for proba, label in [(proba_avant, "Avant calibration"), (proba_apres, "Après isotonique")]:
        try:
            prob_true, prob_pred = calibration_curve(y, proba, n_bins=10, strategy="uniform")
            ax.plot(prob_pred, prob_true, marker="o", label=label)
        except Exception:
            pass
    ax.plot([0, 1], [0, 1], "k--", label="Calibration parfaite")
    ax.set_xlabel("Probabilité prédite")
    ax.set_ylabel("Fraction de vrais abandons")
    ax.set_title("Courbe de calibration — Gradient Boosting")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ARTIFACTS_DIR / fichier, dpi=150)
    plt.close(fig)
    print(f"  Figure : {fichier}")


def fig_auc_par_fenetre(resultats_fenetres, fichier):
    fenetres = [r["semaine_max"] for r in resultats_fenetres]
    aucs_gb = [r["gradient_boosting"]["auc"] for r in resultats_fenetres]
    aucs_lr = [r["logreg"]["auc"] for r in resultats_fenetres]
    aucs_rf = [r["random_forest"]["auc"] for r in resultats_fenetres]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(fenetres, aucs_gb, "o-", color=COULEURS["gb"], label="Gradient Boosting")
    ax.plot(fenetres, aucs_lr, "s--", color=COULEURS["logreg"], label="Régression Logistique")
    ax.plot(fenetres, aucs_rf, "^:", color=COULEURS["rf"], label="Random Forest")
    ax.set_xlabel("Semaine maximale utilisée")
    ax.set_ylabel("AUC (ROC)")
    ax.set_title("AUC selon la précocité de l'alerte")
    ax.set_xticks(fenetres)
    ax.set_ylim(0.5, 1.0)
    ax.legend()
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for s, g in zip(fenetres, aucs_gb):
        ax.annotate(f"{g:.3f}", (s, g), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(ARTIFACTS_DIR / fichier, dpi=150)
    plt.close(fig)
    print(f"  Figure : {fichier}")


def fig_equite(equite_par_dim, fichier):
    noms_dim = {
        "genre": "Genre",
        "situation_handicap": "Handicap",
        "imd_band": "Tranche IMD",
        "age_band": "Tranche d'âge",
    }
    dims_presentes = [k for k in noms_dim if k in equite_par_dim]
    n_dim = len(dims_presentes)
    if n_dim == 0:
        return
    fig, axes = plt.subplots(1, n_dim, figsize=(5 * n_dim, 5))
    if n_dim == 1:
        axes = [axes]
    for idx, dim in enumerate(dims_presentes):
        ax = axes[idx]
        groupes = equite_par_dim[dim]
        noms_g = [g["groupe"] for g in groupes]
        aucs_g = [g["auc"] if g["auc"] is not None else 0.0 for g in groupes]
        ax.bar(noms_g, aucs_g, color=COULEURS["gb"])
        ax.set_title(f"AUC par {noms_dim[dim]}")
        ax.set_ylabel("AUC")
        ax.set_ylim(0.5, 1.0)
        ax.set_xticklabels(noms_g, rotation=30, ha="right", fontsize=8)
    fig.suptitle("Équité du modèle (Gradient Boosting, split aléatoire)", fontsize=10)
    fig.tight_layout()
    fig.savefig(ARTIFACTS_DIR / fichier, dpi=150)
    plt.close(fig)
    print(f"  Figure : {fichier}")


def raison_francaise(feature, valeur, semaine_max=4):
    libelle = LIBELLES_FEATURES.get(feature, feature.replace("_", " "))
    try:
        libelle = libelle.format(semaine_max)
    except Exception:
        pass
    if "aucune_soumission" in feature or "aucun_engagement" in feature:
        return libelle
    if "score_moyen" in feature:
        return f"{libelle} = {float(valeur):.1f}/100"
    if "total_clics" in feature:
        return f"{libelle} = {int(valeur)} clic(s)"
    if "nb_semaines_actives" in feature:
        return f"{libelle} = {int(valeur)} semaine(s)"
    return libelle


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    print("=== Validation rigoureuse PFA OULAD (v2) ===\n")

    # 0. Chargement
    print("0. Chargement des CSV...")
    dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement = charger_csvs()
    print(f"   fact_resultat : {len(fact_resultat)} lignes")
    print(f"   dim_module    : {len(dim_module)} modules x annees")

    # 1. Audit fuite
    print("\n1. Audit des fuites d'information...")
    df_full = construire_inscriptions(
        dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement,
        semaine_max=4, jour_max=28,
    )
    for col in COLONNES_INTERDITES:
        assert col not in COLONNES_CAT + COLONNES_NUM + COLONNES_BOOL, f"FUITE : {col}"
    print("   PASS — aucune variable interdite dans le vecteur de features")
    X_full, y_full, feat_cols = construire_features(df_full)
    print(f"   {len(feat_cols)} features encodees, {len(X_full)} inscriptions")

    # 2. Split aleatoire
    print("\n2. Validation par split aleatoire (80/20 par etudiant)...")
    decoupeur = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
    idx_tr, idx_te = next(decoupeur.split(X_full, y_full, groups=df_full["id_etudiant"]))
    X_tr = X_full.iloc[idx_tr].values
    X_te = X_full.iloc[idx_te].values
    y_tr = y_full.iloc[idx_tr].values
    y_te = y_full.iloc[idx_te].values
    df_te = df_full.iloc[idx_te].reset_index(drop=True)

    prob_majorite = np.full(len(y_te), float(y_tr.mean()))
    prob_heuristique = score_heuristique(df_te)

    logreg = Pipeline([("scaler", StandardScaler()),
                       ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=GRAINE))])
    gb = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
    rf = RandomForestClassifier(random_state=GRAINE, n_estimators=200, n_jobs=1, class_weight="balanced")

    logreg.fit(X_tr, y_tr)
    gb.fit(X_tr, y_tr)
    rf.fit(X_tr, y_tr)

    prob_logreg = logreg.predict_proba(X_te)[:, 1]
    prob_gb = gb.predict_proba(X_te)[:, 1]
    prob_rf = rf.predict_proba(X_te)[:, 1]

    resultats_aleatoire = {
        "majorite": evaluer_modele("Classe majoritaire", prob_majorite, y_te),
        "heuristique": evaluer_modele("Heuristique", prob_heuristique, y_te),
        "logreg": evaluer_modele("Régression Logistique", prob_logreg, y_te),
        "gradient_boosting": evaluer_modele("Gradient Boosting", prob_gb, y_te),
        "random_forest": evaluer_modele("Random Forest", prob_rf, y_te),
    }
    for v in resultats_aleatoire.values():
        print(f"   {v['modele']:30s} AUC={v['auc']:.4f}  F1={v['f1']:.4f}  Brier={v['brier']:.4f}")

    fig_roc({"Majoritaire": prob_majorite, "Heuristique": prob_heuristique,
              "LogReg": prob_logreg, "GB": prob_gb, "RF": prob_rf},
            y_te, "Courbes ROC — split aléatoire (test 20 %)", "roc_aleatoire.png")
    fig_lift(prob_gb, y_te, "lift_gradient_boosting.png")

    # 3. Split temporel
    print("\n3. Validation temporelle (train=2013, test=2014)...")
    modules_2013 = set(dim_module[dim_module["annee"] == 2013]["code_module"])
    modules_2014 = set(dim_module[dim_module["annee"] == 2014]["code_module"])
    modules_seulement_2014 = sorted(modules_2014 - modules_2013)
    modules_seulement_2013 = sorted(modules_2013 - modules_2014)
    print(f"   Modules UNIQUEMENT en 2014 (jamais vus a l'entrainement) : {modules_seulement_2014 or ['aucun']}")
    print(f"   Modules UNIQUEMENT en 2013 (absents du test) : {modules_seulement_2013 or ['aucun']}")
    print("   Traitement : code_module n'est pas une feature -> inclus normalement")

    masque_2013 = (df_full["annee"] == 2013).values
    masque_2014 = (df_full["annee"] == 2014).values
    n_2013 = int(masque_2013.sum())
    n_2014 = int(masque_2014.sum())

    X_arr = X_full.values
    y_arr = y_full.values
    X_tr_t, X_te_t = X_arr[masque_2013], X_arr[masque_2014]
    y_tr_t, y_te_t = y_arr[masque_2013], y_arr[masque_2014]
    df_te_t = df_full[masque_2014].reset_index(drop=True)

    prob_maj_t = np.full(len(y_te_t), float(y_tr_t.mean()))
    prob_heur_t = score_heuristique(df_te_t)

    logreg_t = Pipeline([("scaler", StandardScaler()),
                          ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=GRAINE))])
    gb_t = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
    rf_t = RandomForestClassifier(random_state=GRAINE, n_estimators=200, n_jobs=1, class_weight="balanced")

    logreg_t.fit(X_tr_t, y_tr_t)
    gb_t.fit(X_tr_t, y_tr_t)
    rf_t.fit(X_tr_t, y_tr_t)

    prob_logreg_t = logreg_t.predict_proba(X_te_t)[:, 1]
    prob_gb_t = gb_t.predict_proba(X_te_t)[:, 1]
    prob_rf_t = rf_t.predict_proba(X_te_t)[:, 1]

    resultats_temporel = {
        "majorite": evaluer_modele("Classe majoritaire", prob_maj_t, y_te_t),
        "heuristique": evaluer_modele("Heuristique", prob_heur_t, y_te_t),
        "logreg": evaluer_modele("Régression Logistique", prob_logreg_t, y_te_t),
        "gradient_boosting": evaluer_modele("Gradient Boosting", prob_gb_t, y_te_t),
        "random_forest": evaluer_modele("Random Forest", prob_rf_t, y_te_t),
    }
    print(f"   n_train=2013={n_2013}, n_test=2014={n_2014}")
    print(f"   Taux abandon train : {y_tr_t.mean():.4f}, test : {y_te_t.mean():.4f}")
    for v in resultats_temporel.values():
        print(f"   {v['modele']:30s} AUC={v['auc']:.4f}  F1={v['f1']:.4f}  Brier={v['brier']:.4f}")

    fig_roc({"Majoritaire": prob_maj_t, "Heuristique": prob_heur_t,
              "LogReg": prob_logreg_t, "GB": prob_gb_t, "RF": prob_rf_t},
            y_te_t, "Courbes ROC — split temporel (train 2013, test 2014)", "roc_temporel.png")

    # 4. Fenetres d'alerte
    print("\n4. Fenetres d'alerte (semaines 2, 4, 6, 8)...")
    FENETRES = [(2, 14), (4, 28), (6, 42), (8, 56)]
    resultats_fenetres = []
    for sem_max, jour_max in FENETRES:
        df_f = construire_inscriptions(
            dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement,
            semaine_max=sem_max, jour_max=jour_max,
        )
        X_f, y_f, _ = construire_features(df_f)
        dec = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
        idx_trf, idx_tef = next(dec.split(X_f, y_f, groups=df_f["id_etudiant"]))
        Xf_tr = X_f.iloc[idx_trf].values
        Xf_te = X_f.iloc[idx_tef].values
        yf_tr = y_f.iloc[idx_trf].values
        yf_te = y_f.iloc[idx_tef].values

        gb_f = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
        lr_f = Pipeline([("s", StandardScaler()),
                          ("c", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=GRAINE))])
        rf_f = RandomForestClassifier(random_state=GRAINE, n_estimators=200, n_jobs=1, class_weight="balanced")

        gb_f.fit(Xf_tr, yf_tr)
        lr_f.fit(Xf_tr, yf_tr)
        rf_f.fit(Xf_tr, yf_tr)

        r = {
            "semaine_max": sem_max,
            "jour_max": jour_max,
            "n_train": int(len(Xf_tr)),
            "n_test": int(len(Xf_te)),
            "logreg": evaluer_modele("logreg", lr_f.predict_proba(Xf_te)[:, 1], yf_te),
            "gradient_boosting": evaluer_modele("gb", gb_f.predict_proba(Xf_te)[:, 1], yf_te),
            "random_forest": evaluer_modele("rf", rf_f.predict_proba(Xf_te)[:, 1], yf_te),
        }
        resultats_fenetres.append(r)
        print(f"   Sem {sem_max:2d} | GB AUC={r['gradient_boosting']['auc']:.4f} | LR AUC={r['logreg']['auc']:.4f} | RF AUC={r['random_forest']['auc']:.4f}")

    fig_auc_par_fenetre(resultats_fenetres, "auc_par_fenetre.png")

    # 5. Metriques d'utilite
    print("\n5. Metriques d'utilite (lift, top 5/10/20%)...")
    lift_data = {}
    for k in (0.05, 0.10, 0.20):
        r = lift_top_k(prob_gb, y_te, k)
        lift_data[f"top_{int(k*100)}_pct"] = r
        print(f"   Top {int(k*100):3d}% | {r['n_inscrits']:5d} inscrits | precision={r['precision']:.4f} | rappel={r['rappel']:.4f} | lift={r['lift']:.4f}")

    conseil_seuil = {
        "contexte": (
            f"Seuils calcules sur le jeu de test aleatoire (n={len(prob_gb)} inscriptions, toutes annees confondues). "
            "Ce sont les N-emes scores les plus eleves du jeu de test. "
            "Ils ne correspondent PAS a une semaine d'activite : pour une application pratique, "
            "recalculer sur la population active du moment."
        )
    }
    for N_cap in (10, 25, 50):
        seuil = float(np.sort(prob_gb)[::-1][min(N_cap - 1, len(prob_gb) - 1)])
        conseil_seuil[f"N_{N_cap}"] = {
            "capacite_par_semaine": N_cap,
            "seuil_recommande": round(seuil, 3),
            "description": (
                f"{N_cap}e score le plus eleve parmi les {len(prob_gb)} inscriptions du jeu de test "
                f"(seuil de classement, non operationnel tel quel)"
            ),
        }
        print(f"   Capacite {N_cap:3d} etu/sem => seuil propose = {seuil:.3f}")

    # 6. Calibration
    print("\n6. Calibration...")
    brier_avant = float(brier_score_loss(y_te, prob_gb))
    print(f"   Brier avant calibration : {brier_avant:.4f}")
    gb_calib = CalibratedClassifierCV(
        GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4),
        cv=5, method="isotonic",
    )
    gb_calib.fit(X_tr, y_tr)
    prob_gb_calib = gb_calib.predict_proba(X_te)[:, 1]
    brier_apres = float(brier_score_loss(y_te, prob_gb_calib))
    print(f"   Brier apres isotonique  : {brier_apres:.4f}")
    fig_calibration(prob_gb, prob_gb_calib, y_te, "calibration_gradient_boosting.png")
    utiliser_calibre = bool((brier_avant - brier_apres) >= 0.005)
    prob_final = prob_gb_calib if utiliser_calibre else prob_gb
    modele_final = gb_calib if utiliser_calibre else gb
    nom_modele_final = "gradient_boosting_calibre" if utiliser_calibre else "gradient_boosting"
    print(f"   Modele final : {nom_modele_final} ({'retenu' if utiliser_calibre else 'gain insuffisant, non retenu'})")

    # 7. Explicabilite
    print("\n7. Explicabilite (importance par permutation)...")
    perm = permutation_importance(gb, X_te, y_te, n_repeats=10, random_state=GRAINE,
                                   n_jobs=1, scoring="roc_auc")
    perm_importances = sorted(zip(feat_cols, perm.importances_mean.tolist()),
                               key=lambda p: p[1], reverse=True)
    top_perm = [{"feature": f, "importance": round(float(v), 6)}
                for f, v in perm_importances[:15] if v > 0]
    print("   Top 5 (permutation AUC) :")
    for fi in top_perm[:5]:
        print(f"     {fi['feature']:45s} {fi['importance']:.6f}")

    shap_ok = False
    top_features_final = top_perm
    try:
        import shap
        explainer = shap.TreeExplainer(gb)
        shap_values = explainer.shap_values(X_te[:500])
        shap_mean = np.abs(shap_values).mean(axis=0).tolist()
        shap_importances = sorted(zip(feat_cols, shap_mean), key=lambda p: p[1], reverse=True)
        top_features_final = [{"feature": f, "importance": round(float(v), 6)}
                               for f, v in shap_importances[:15]]
        noms_s = [d["feature"] for d in top_features_final[:15]]
        vals_s = [d["importance"] for d in top_features_final[:15]]
        noms_fr_s = []
        for n in noms_s:
            lbl = LIBELLES_FEATURES.get(n, n.replace("_", " "))
            try:
                lbl = lbl.format(4)
            except Exception:
                pass
            noms_fr_s.append(lbl)
        fig_s, ax_s = plt.subplots(figsize=(9, 6))
        ax_s.barh(range(len(noms_fr_s)), vals_s, color=COULEURS["gb"])
        ax_s.set_yticks(range(len(noms_fr_s)))
        ax_s.set_yticklabels(noms_fr_s, fontsize=8)
        ax_s.set_xlabel("Valeur SHAP moyenne |E[|shap(x)|]|")
        ax_s.set_title("Importance SHAP — Gradient Boosting (500 inscriptions test)")
        fig_s.tight_layout()
        fig_s.savefig(ARTIFACTS_DIR / "importance_shap.png", dpi=150)
        plt.close(fig_s)
        shap_ok = True
        print("   Figure SHAP : importance_shap.png")
    except Exception as e:
        print(f"   SHAP erreur ({e}) -> importance par permutation")
        noms_p = [d["feature"] for d in top_perm[:15]]
        vals_p = [d["importance"] for d in top_perm[:15]]
        noms_fr_p = []
        for n in noms_p:
            lbl = LIBELLES_FEATURES.get(n, n.replace("_", " "))
            try:
                lbl = lbl.format(4)
            except Exception:
                pass
            noms_fr_p.append(lbl)
        fig_p, ax_p = plt.subplots(figsize=(9, 6))
        ax_p.barh(range(len(noms_fr_p)), vals_p, color=COULEURS["gb"])
        ax_p.set_yticks(range(len(noms_fr_p)))
        ax_p.set_yticklabels(noms_fr_p, fontsize=8)
        ax_p.set_xlabel("Importance par permutation (AUC)")
        ax_p.set_title("Top features — Gradient Boosting (permutation)")
        fig_p.tight_layout()
        fig_p.savefig(ARTIFACTS_DIR / "importance_permutation.png", dpi=150)
        plt.close(fig_p)
        print("   Figure : importance_permutation.png")

    top3_raisons = [raison_francaise(d["feature"], 0.0, 4) for d in top_features_final[:3]]
    print("   Top 3 raisons en francais :")
    for r in top3_raisons:
        print(f"     - {r}")

    # 8. Equite
    print("\n8. Equite...")
    equite_par_dim = {}
    for dim in ("genre", "situation_handicap", "imd_band", "age_band"):
        groupes = df_te[dim].fillna("manquant").values
        equite_par_dim[dim] = equite_par_groupe(prob_final, y_te, groupes)
        print(f"   {dim} :")
        for g in equite_par_dim[dim]:
            print(f"     {g['groupe']:25s} n={g['n']:5d} auc={g['auc']}  tpr={g['tpr']:.4f}  fpr={g['fpr']:.4f}  taux_signale={g['taux_signale_seuil_05']:.4f}")

    ecarts_equite = {}
    for dim, groupes_liste in equite_par_dim.items():
        aucs_g = [g["auc"] for g in groupes_liste if g["auc"] is not None]
        if len(aucs_g) >= 2:
            ecart = round(float(max(aucs_g) - min(aucs_g)), 4)
            ecarts_equite[dim] = ecart
            if ecart > 0.05:
                print(f"   ATTENTION : ecart AUC de {ecart:.4f} sur '{dim}'")

    fig_equite(equite_par_dim, "equite_par_groupe.png")

    # 9. Sauvegarde modele
    print("\n9. Sauvegarde du modele final...")
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": modele_final,
        "feature_columns": feat_cols,
        "version": "v2",
        "semaine_max": 4,
        "jour_max": 28,
        "graine": GRAINE,
        "top_features": top_features_final[:10],
        "top3_raisons_fr": top3_raisons,
    }
    joblib.dump(bundle, MODEL_PATH)
    print(f"   {MODEL_PATH}")

    # 10. metrics.json
    import datetime as _dt
    figures_produites = ["roc_aleatoire.png", "roc_temporel.png", "lift_gradient_boosting.png",
                          "calibration_gradient_boosting.png", "auc_par_fenetre.png", "equite_par_groupe.png"]
    if shap_ok:
        figures_produites.insert(4, "importance_shap.png")
    else:
        figures_produites.insert(4, "importance_permutation.png")

    metrics = {
        "version": "v2",
        "date_entrainement": _dt.date.today().isoformat(),
        "cible": "a_abandonne (resultat_final == 'Withdrawn')",
        "fenetre_features": "semaine <= 4 (engagement), jour_soumission <= 28 (evaluations)",
        "graine": GRAINE,
        "n_inscriptions_total": int(len(df_full)),
        "n_train_aleatoire": int(len(X_tr)),
        "n_test_aleatoire": int(len(X_te)),
        "taux_abandon_train": round(float(y_tr.mean()), 4),
        "taux_abandon_test": round(float(y_te.mean()), 4),
        "audit_fuite": "PASS — aucune variable interdite (resultat_final, a_abandonne, jour_desinscription) dans le vecteur de features",
        "split_aleatoire": {
            "description": "Split 80/20 par id_etudiant (GroupShuffleSplit, graine 42)",
            "resultats": resultats_aleatoire,
        },
        "split_temporel": {
            "description": "Entrainement sur annee==2013, test sur annee==2014",
            "modules_seulement_2014": modules_seulement_2014,
            "modules_seulement_2013": modules_seulement_2013,
            "traitement_modules_absents": "Inclus normalement : code_module n'est pas une feature du modele",
            "n_train_2013": n_2013,
            "n_test_2014": n_2014,
            "taux_abandon_2013": round(float(y_tr_t.mean()), 4),
            "taux_abandon_2014": round(float(y_te_t.mean()), 4),
            "resultats": resultats_temporel,
        },
        "fenetres_alerte": resultats_fenetres,
        "metriques_utilite_top_k": {
            "modele": "gradient_boosting",
            "split": "aleatoire",
            "lift_data": lift_data,
        },
        "conseil_seuil_par_capacite": conseil_seuil,
        "calibration": {
            "modele": "gradient_boosting",
            "brier_avant": round(brier_avant, 4),
            "brier_apres_isotonique": round(brier_apres, 4),
            "calibration_retenue": utiliser_calibre,
            "modele_final": nom_modele_final,
        },
        "explicabilite": {
            "methode": "SHAP TreeExplainer" if shap_ok else "Importance par permutation (AUC)",
            "top_features": top_features_final[:10],
            "top3_raisons_francais": top3_raisons,
        },
        "equite": {
            "description": "AUC, TPR, FPR et taux_signale (seuil 0.5) par sous-groupe",
            "modele": nom_modele_final,
            "ecarts_auc_max": ecarts_equite,
            "details": equite_par_dim,
        },
        "modele_retenu": nom_modele_final,
        "importance_variables": top_features_final[:15],
        "figures": figures_produites,
    }

    metrics_path = MODEL_PATH.parent / "metrics.json"
    metrics_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False, cls=_NpEncoder),
                            encoding="utf-8")
    print(f"   metrics.json sauvegarde")

    print("\n=== TERMINE ===")
    for f in sorted(ARTIFACTS_DIR.glob("*.png")):
        print(f"  {f.name}")
    gb_key = nom_modele_final.replace("_calibre", "")
    auc_al = resultats_aleatoire.get(gb_key, resultats_aleatoire["gradient_boosting"])["auc"]
    print(f"Modele retenu : {nom_modele_final} | AUC aleatoire = {auc_al}")
    print(f"AUC temporelle (GB 2013->2014) = {resultats_temporel['gradient_boosting']['auc']}")


if __name__ == "__main__":
    main()
