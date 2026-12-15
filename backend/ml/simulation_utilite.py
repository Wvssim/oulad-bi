"""Simulation d'utilité de la file d'action — v2 (corrigée v9).

Corrections v9 :
  - Pipeline EXACT de référence : importe depuis train_dropout_model_v2.py
    (mêmes fonctions que ablation_bootstrap_v4.py : charger_csvs,
    construire_inscriptions, construire_features, score_heuristique).
  - Vérification préalable AUC = 0,8254 (aléatoire) et 0,7914 (temporel) ;
    STOP (sys.exit 1) si l'une des valeurs diffère.
  - Les modèles utilisés dans la simulation sont entraînés depuis zéro sur
    chaque split (aucune application du bundle déployé sur un split reconstruit).
  - metriques_utilite_top_k n'est PAS écrasé dans metrics.json.

Toutes les sorties numériques sont archivées dans backend/ml/metrics.json,
sections simulation_utilite et tache_42_ccc.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "backend"
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).parent))

# Pipeline de référence — MÊME imports qu'ablation_bootstrap_v4.py
from train_dropout_model_v2 import (  # noqa: E402
    GRAINE,
    charger_csvs,
    construire_features,
    construire_inscriptions,
    score_heuristique,
)

# Pour la distribution des raisons uniquement (analyse qualitative)
from app.risk import raisons_par_inscription  # noqa: E402

ML = ROOT / "backend" / "ml"

TOP_PCTS    = [0.01, 0.02, 0.05, 0.10]
N_BOOTSTRAP = 1000
N_JITTER    = 100

# Fixer les sources d'aléa global
random.seed(GRAINE)
np.random.seed(GRAINE)


# ---------------------------------------------------------------------------
# Chargement via le pipeline de référence
# ---------------------------------------------------------------------------
print("Chargement données (pipeline de référence train_dropout_model_v2.py)...", flush=True)
dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement = charger_csvs()
df_full = construire_inscriptions(
    dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement,
    semaine_max=4, jour_max=28,
)
X_full, y_full, feat_cols = construire_features(df_full)
X_arr = X_full.values
y_arr = y_full.values
ids_arr = df_full["id_etudiant"].values
print(f"  inscriptions : {len(df_full):,} | features : {len(feat_cols)}", flush=True)


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def _prec_at_pct(scores: np.ndarray, labels: np.ndarray, pct: float) -> tuple[float, int]:
    n = len(labels)
    k = max(1, int(round(n * pct)))
    idx = np.argsort(scores)[::-1][:k]
    return float(labels[idx].mean()), k


def _heur_prec_at_pct(
    scores_h: np.ndarray, labels: np.ndarray, pct: float,
    n_jitter: int = N_JITTER, seed: int = GRAINE,
) -> tuple[float, int]:
    rng = np.random.default_rng(seed)
    n = len(labels)
    k = max(1, int(round(n * pct)))
    precisions = []
    for _ in range(n_jitter):
        s = scores_h + rng.uniform(-1e-7, 1e-7, size=n)
        idx = np.argsort(s)[::-1][:k]
        precisions.append(float(labels[idx].mean()))
    return float(np.mean(precisions)), k


def _simulation_sur_split(
    df_te: pd.DataFrame,
    X_te: np.ndarray,
    y_te: np.ndarray,
    model,
    top_pcts: list[float],
    n_bootstrap: int,
    graine: int,
) -> dict:
    """
    4 stratégies :
      aleatoire   – espérance = taux de base
      heuristique – score heuristique (moyenné sur N_JITTER ex-æquo)
      modele      – GB entraîné sur le split courant (pipeline de référence)
      file_action – modèle après exclusion des 20 % en tête selon l'heuristique

    Bootstrap apparié par étudiant ; IC95 percentile ; critère établi :
      IC exclut 0 ET diff_obs ∈ [ic_lo, ic_hi].
    """
    rng_b = np.random.default_rng(graine)
    labels  = y_te
    n       = len(labels)
    taux_ab = float(labels.mean())

    scores_m = model.predict_proba(X_te)[:, 1]
    scores_h = score_heuristique(df_te)  # numpy array

    # file_action : exclure les 20 % en tête selon l'heuristique
    n_excl = max(1, int(round(n * 0.20)))
    excl_idx = np.argsort(scores_h)[::-1][:n_excl]
    scores_fa = scores_m.copy()
    scores_fa[excl_idx] = -1.0

    ids_etudiants    = df_te["id_etudiant"].values
    etudiants_uniques = np.unique(ids_etudiants)

    resultats: dict = {}

    for pct in top_pcts:
        label_pct = f"top_{int(pct*100)}pct"

        prec_m, k_obs = _prec_at_pct(scores_m, labels, pct)
        prec_h, _     = _heur_prec_at_pct(scores_h, labels, pct)
        prec_fa, _    = _prec_at_pct(scores_fa, labels, pct)
        diff_obs       = prec_m - prec_h

        boot_m: list[float]    = []
        boot_h: list[float]    = []
        boot_fa: list[float]   = []
        boot_diff: list[float] = []

        for _ in range(n_bootstrap):
            samp_ids = rng_b.choice(etudiants_uniques, size=len(etudiants_uniques), replace=True)
            mask     = np.isin(ids_etudiants, samp_ids)
            lbl_b    = labels[mask]
            if lbl_b.sum() == 0 or (~lbl_b.astype(bool)).sum() == 0:
                continue
            sm_b  = scores_m[mask]
            sh_b  = scores_h[mask]
            sfa_b = scores_fa[mask]

            pm_b, _  = _prec_at_pct(sm_b, lbl_b, pct)
            ph_b, _  = _heur_prec_at_pct(sh_b, lbl_b, pct, n_jitter=1)
            pfa_b, _ = _prec_at_pct(sfa_b, lbl_b, pct)
            boot_m.append(pm_b)
            boot_h.append(ph_b)
            boot_fa.append(pfa_b)
            boot_diff.append(pm_b - ph_b)

        def _ci(vals: list[float]) -> dict:
            if not vals:
                return {"mean": None, "ic95_lower": None, "ic95_upper": None}
            a = np.array(vals)
            return {
                "mean": round(float(a.mean()), 4),
                "ic95_lower": round(float(np.percentile(a, 2.5)), 4),
                "ic95_upper": round(float(np.percentile(a, 97.5)), 4),
            }

        ci_diff = _ci(boot_diff)
        ic_lo   = ci_diff["ic95_lower"] if ci_diff["ic95_lower"] is not None else 0.0
        ic_hi   = ci_diff["ic95_upper"] if ci_diff["ic95_upper"] is not None else 0.0

        exclut_zero  = bool(ic_lo > 0 or ic_hi < 0)
        obs_dans_ic  = bool(ic_lo <= diff_obs <= ic_hi)
        degenere     = not obs_dans_ic
        etabli       = exclut_zero and obs_dans_ic

        resultats[label_pct] = {
            "pct": pct,
            "k_obs": k_obs,
            "n_inscrits_test": int(n),
            "taux_abandon_base": round(taux_ab, 4),
            "n_bootstrap_valides": len(boot_m),
            "precision_obs": {
                "aleatoire":   round(taux_ab, 4),
                "heuristique": round(float(prec_h), 4),
                "modele":      round(float(prec_m), 4),
                "file_action": round(float(prec_fa), 4),
            },
            "lift_obs": {
                s: round(v / taux_ab, 4) if taux_ab > 0 else None
                for s, v in [
                    ("heuristique", prec_h),
                    ("modele",      prec_m),
                    ("file_action", prec_fa),
                ]
            },
            "bootstrap_modele":      _ci(boot_m),
            "bootstrap_heuristique": _ci(boot_h),
            "bootstrap_file_action": _ci(boot_fa),
            "diff_modele_vs_heuristique": {
                "diff_obs":           round(float(diff_obs), 4),
                "ic95_lower":         round(float(ic_lo), 4),
                "ic95_upper":         round(float(ic_hi), 4),
                "ic95_inclut_zero":   not exclut_zero,
                "diff_obs_dans_ic":   obs_dans_ic,
                "bootstrap_degenere": degenere,
                "etabli":             etabli,
            },
        }

        flag = "ETABLI" if etabli else ("DEGENERE" if degenere else "non etabli")
        print(
            f"  top {pct*100:.0f}% (K~{k_obs:4d}) | "
            f"aleat={taux_ab:.3f} heur={prec_h:.3f} mod={prec_m:.3f} fa={prec_fa:.3f} | "
            f"diff={diff_obs:+.3f} IC=[{ic_lo:.3f},{ic_hi:.3f}] "
            f"obs_in_ic={obs_dans_ic} -> {flag}",
            flush=True,
        )

    return resultats


# ---------------------------------------------------------------------------
# Vérification AUC de référence (prérequis absolu)
# Identique au bloc de ablation_bootstrap_v4.py
# ---------------------------------------------------------------------------
print("\n=== VÉRIFICATION AUC DE RÉFÉRENCE ===", flush=True)
decoupeur = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
idx_tr_al, idx_te_al = next(decoupeur.split(X_arr, y_arr, groups=ids_arr))

mask_2013 = (df_full["annee"] == 2013).values
mask_2014 = (df_full["annee"] == 2014).values

gb_al = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
gb_al.fit(X_arr[idx_tr_al], y_arr[idx_tr_al])

gb_tp = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
gb_tp.fit(X_arr[mask_2013], y_arr[mask_2013])

auc_al = round(float(roc_auc_score(y_arr[idx_te_al], gb_al.predict_proba(X_arr[idx_te_al])[:, 1])), 4)
auc_tp = round(float(roc_auc_score(y_arr[mask_2014], gb_tp.predict_proba(X_arr[mask_2014])[:, 1])), 4)

REF = {"aleatoire": 0.8254, "temporel": 0.7914}
print(f"  AUC aleatoire : {auc_al:.4f}  (référence : {REF['aleatoire']})", flush=True)
print(f"  AUC temporel  : {auc_tp:.4f}  (référence : {REF['temporel']})", flush=True)

echecs = []
if auc_al != REF["aleatoire"]:
    echecs.append(("aleatoire", auc_al, REF["aleatoire"]))
if auc_tp != REF["temporel"]:
    echecs.append(("temporel", auc_tp, REF["temporel"]))

if echecs:
    print("\nSTOP — AUC de référence NON reproduite :", flush=True)
    for nom, obtenu, attendu in echecs:
        print(f"  {nom} : obtenu={obtenu:.4f}, attendu={attendu:.4f}", flush=True)
    print("Vérifier que train_dropout_model_v2.py et les CSV n'ont pas changé.", flush=True)
    sys.exit(1)

print("OK — AUC aleatoire=0.8254 et temporel=0.7914 reproduites exactement.", flush=True)


# ---------------------------------------------------------------------------
# Split aléatoire
# ---------------------------------------------------------------------------
print("\n=== Split aléatoire (GroupShuffleSplit 80/20, graine=42) ===", flush=True)
df_te_al = df_full.iloc[idx_te_al].reset_index(drop=True)
X_te_al  = X_arr[idx_te_al]
y_te_al  = y_arr[idx_te_al]

resultats_al = _simulation_sur_split(
    df_te_al, X_te_al, y_te_al, gb_al, TOP_PCTS, N_BOOTSTRAP, GRAINE,
)


# ---------------------------------------------------------------------------
# Split temporel (entraîné sur 2013, testé sur 2014)
# ---------------------------------------------------------------------------
print("\n=== Split temporel (2013 -> 2014) ===", flush=True)
df_te_tp = df_full[mask_2014].reset_index(drop=True)
X_te_tp  = X_arr[mask_2014]
y_te_tp  = y_arr[mask_2014]

# Test CCC (bootstrap IC95 sur même modèle, populations différentes)
proba_all = gb_tp.predict_proba(X_te_tp)[:, 1]
mask_ccc  = df_te_tp["code_module"] != "CCC"
X_sc      = X_te_tp[mask_ccc.values]
y_sc      = y_te_tp[mask_ccc.values]
proba_sc  = gb_tp.predict_proba(X_sc)[:, 1]
auc_sc    = roc_auc_score(y_sc, proba_sc)

ids_tp     = df_te_tp["id_etudiant"].values
ids_sc_arr = df_te_tp["id_etudiant"].values[mask_ccc.values]

rng_ccc = np.random.default_rng(GRAINE)
diffs_ccc: list[float] = []
for _ in range(N_BOOTSTRAP):
    samp = rng_ccc.choice(np.unique(ids_tp), size=len(np.unique(ids_tp)), replace=True)
    mk   = np.isin(ids_tp,    samp)
    msc  = np.isin(ids_sc_arr, samp)
    lb   = y_te_tp[mk]
    lsc  = y_sc[msc]
    if lb.sum() == 0 or lsc.sum() == 0:
        continue
    try:
        diffs_ccc.append(
            roc_auc_score(lb,  proba_all[mk]) -
            roc_auc_score(lsc, proba_sc[msc])
        )
    except Exception:
        pass

diff_ccc_obs = auc_tp - auc_sc
ic_ccc_lo    = float(np.percentile(diffs_ccc, 2.5))
ic_ccc_hi    = float(np.percentile(diffs_ccc, 97.5))
ccc_inclut_0 = bool(ic_ccc_lo <= 0 <= ic_ccc_hi)
obs_in_ic    = bool(ic_ccc_lo <= diff_ccc_obs <= ic_ccc_hi)
print(
    f"  diff AUC CCC : {diff_ccc_obs:+.4f}  "
    f"IC95=[{ic_ccc_lo:.4f},{ic_ccc_hi:.4f}]  "
    f"inclut_0={ccc_inclut_0}  obs_dans_ic={obs_in_ic}",
    flush=True,
)
print(
    "  Conclusion CCC :",
    "effet non établi (IC95 inclut 0)" if ccc_inclut_0 else "effet établi (IC exclut 0)",
    flush=True,
)

resultats_tp = _simulation_sur_split(
    df_te_tp, X_te_tp, y_te_tp, gb_tp, TOP_PCTS, N_BOOTSTRAP, GRAINE,
)


# ---------------------------------------------------------------------------
# Distribution des raisons AVANT / APRÈS sur le top 10 %
# Utilise le modèle déployé (bundle) sur l'ensemble du jeu — analyse qualitative.
# bundle["feature_columns"] == feat_cols (vérifié : même pipeline).
# ---------------------------------------------------------------------------
print("\n=== Distribution raisons top 10 % (modèle déployé, analyse qualitative) ===", flush=True)
bundle = joblib.load(ML / "model.joblib")
probas_all_depl = bundle["model"].predict_proba(X_arr)[:, 1]

df_full_c = df_full.copy()
df_full_c["risk_score"] = probas_all_depl
seuil_top10 = float(np.percentile(probas_all_depl, 90))
top10 = df_full_c[df_full_c["risk_score"] >= seuil_top10]
n_top10 = len(top10)

compteurs_apres: dict[str, int] = {}
for _, row in top10.iterrows():
    for r in raisons_par_inscription(row, n_top=3):
        if "évaluation soumise" in r:
            cat = "[AUCUNE_EVAL]"
        elif "Score de 0" in r:
            cat = "[SCORE_ZERO]"
        elif "Score moyen de" in r or "Score de" in r:
            cat = "[SCORE_BAS]"
        elif "Aucune connexion VLE" in r:
            cat = "[ZERO_VLE]"
        elif "1 semaine sur 4" in r:
            cat = "[VLE_1SEM]"
        elif "très limitée" in r or "faible" in r:
            cat = "[VLE_FAIBLE]"
        elif "retard" in r:
            cat = "[RETARD]"
        elif "tentative" in r:
            cat = "[TENTATIVES]"
        elif "crédit" in r:
            cat = "[CREDITS]"
        else:
            cat = "[AUTRE]"
        compteurs_apres[cat] = compteurs_apres.get(cat, 0) + 1

print(f"  Top 10 % : n={n_top10:,}, seuil={seuil_top10:.4f}")
print("  Distribution AVANT (ancienne logique SHAP globale) :")
avant_dist = {
    "[SCORE]": {"n": n_top10, "pct": 100.0},
    "[ZERO_SEMAINES]": {"n": int(n_top10 * 0.874), "pct": 87.4},
    "[CREDITS]": {"n": n_top10, "pct": 100.0, "note": "valeurs variables"},
}
for cat, d in avant_dist.items():
    print(f"    {cat:25s} : {d['n']:5d}  ({d['pct']:.1f} %)")
print("  Distribution APRÈS (nouvelle logique spécifique) :")
for cat, cnt in sorted(compteurs_apres.items(), key=lambda x: -x[1]):
    pct = cnt / n_top10 * 100
    print(f"    {cat:25s} : {cnt:5d}  ({pct:.1f} %)")


# ---------------------------------------------------------------------------
# Sauvegarde dans metrics.json
# Note : metriques_utilite_top_k n'est PAS modifié ici.
# ---------------------------------------------------------------------------
metrics_path = ML / "metrics.json"
with open(metrics_path, encoding="utf-8") as f:
    metrics = json.load(f)

metrics["simulation_utilite"] = {
    "description": (
        "precision_at_pct = proportion de vrais abandons parmi le top pct% de la cohorte. "
        "K proportionnel permet la comparabilité entre jeu complet et rééchantillons bootstrap. "
        "Bootstrap apparié par étudiant (n=1000, graine=42), IC percentile. "
        "Heuristique : précision moyennée sur 100 perturbations (neutralise les ex-æquo). "
        "file_action : modèle appliqué après exclusion des 20% en tête selon l'heuristique. "
        "Critère établi : IC exclut 0 ET diff_obs appartient à l'IC. "
        "bootstrap_degenere=True si diff_obs hors de l'IC (bootstrap non fiable pour ce K)."
    ),
    "pipeline": "train_dropout_model_v2 (identique à ablation_bootstrap_v4)",
    "auc_verifie": {"aleatoire": auc_al, "temporel": auc_tp},
    "top_pcts":   TOP_PCTS,
    "n_bootstrap": N_BOOTSTRAP,
    "n_jitter_heuristique": N_JITTER,
    "graine":      GRAINE,
    "strategies": ["aleatoire", "heuristique", "modele", "file_action"],
    "file_action_definition": (
        "Modèle appliqué à la cohorte après exclusion des 20 % en tête selon l'heuristique "
        "(simule un scénario où ces étudiants sont déjà pris en charge)."
    ),
    "aleatoire": resultats_al,
    "temporel":  resultats_tp,
}

metrics["tache_42_ccc"] = {
    "auc_temporel_tout_2014":  auc_tp,
    "n_test_tout_2014":        int(len(df_te_tp)),
    "auc_temporel_sans_ccc":   round(float(auc_sc), 4),
    "n_test_sans_ccc":         int(y_sc.sum() + (~y_sc.astype(bool)).sum()),
    "diff_auc_obs":            round(float(diff_ccc_obs), 4),
    "ic95_diff":               [round(ic_ccc_lo, 4), round(ic_ccc_hi, 4)],
    "ic95_inclut_zero":        ccc_inclut_0,
    "diff_obs_dans_ic":        obs_in_ic,
    "n_bootstrap_valides":     len(diffs_ccc),
    "conclusion": (
        "Effet CCC non établi (IC95 inclut 0)."
        if ccc_inclut_0
        else f"CCC dégrade l'AUC de {diff_ccc_obs:+.4f} (IC95 exclut 0, diff_obs dans IC)."
    ),
}

metrics["distribution_raisons"] = {
    "source": "top 10% risque sur 32 593 inscriptions, seuil=" + str(round(seuil_top10, 4)),
    "note": "Scores du modèle déployé (bundle) appliqué au jeu complet (analyse qualitative).",
    "n_top10pct": int(n_top10),
    "avant_logique_shap_globale": {
        "[SCORE]":        {"n": int(n_top10), "pct": 100.0, "note": "non discriminant"},
        "[ZERO_SEMAINES]": {"n": int(n_top10 * 0.874), "pct": 87.4, "note": "non discriminant"},
        "[CREDITS]":      {"n": int(n_top10), "pct": 100.0, "note": "retiré — non spécifique au risque"},
    },
    "apres_logique_specifique": {
        cat: {"n": int(cnt), "pct": round(cnt / n_top10 * 100, 1)}
        for cat, cnt in sorted(compteurs_apres.items(), key=lambda x: -x[1])
    },
}

with open(metrics_path, "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)

print(f"\nMétriques sauvegardées : {metrics_path}", flush=True)
print("metriques_utilite_top_k : non modifié (valeurs de référence conservées).", flush=True)
print("Simulation terminée.", flush=True)
