"""Simulation d'utilité de la file d'action — v2 (corrigée).

Corrections apportées :
  - K exprimé en proportion de la cohorte (top 1 %, 2 %, 5 %, 10 %) pour que le
    bootstrap reste comparable entre le jeu complet et les rééchantillons.
  - Bootstrap apparié par étudiant : modèle ET heuristique calculés sur le MÊME
    rééchantillon avant de faire la différence.
  - Heuristique : précision moyennée sur N_JITTER=100 perturbations aléatoires
    (graine 42) pour neutraliser les ex-æquo.
  - Remplacement de « modele_ns » (simulation artificielle) par « file_action » :
    modèle appliqué à la population après exclusion des 20 % les plus signalés par
    l'heuristique (simulant des étudiants déjà pris en charge).
  - Critère « établi » : IC95 exclut 0 ET diff_obs est contenu dans l'IC.
    Si diff_obs est hors de l'IC, le bootstrap est signalé comme dégénéré.
  - Distribution des raisons AVANT/APRÈS sur le top 10 % archivée.

Toutes les sorties numériques sont archivées dans backend/ml/metrics.json,
section simulation_utilite.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.features_inscriptions import construire_inscriptions_brutes
from app.ml_features import construire_matrice_features
from app.risk import raisons_par_inscription, risque_heuristique

DATA = ROOT / "backend" / "data"
ML   = ROOT / "backend" / "ml"

TOP_PCTS   = [0.01, 0.02, 0.05, 0.10]   # proportions au lieu de K fixes
N_BOOTSTRAP = 1000
N_JITTER    = 100   # répétitions pour l'heuristique (ex-æquo)
GRAINE      = 42


# ---------------------------------------------------------------------------
# Chargement
# ---------------------------------------------------------------------------
print("Chargement données...", flush=True)
dim_etudiant    = pd.read_csv(DATA / "dim_etudiant.csv")
dim_module      = pd.read_csv(DATA / "dim_module.csv")
fact_resultat   = pd.read_csv(DATA / "fact_resultat.csv")
fact_evaluation = pd.read_csv(DATA / "fact_evaluation.csv")
agg_engagement  = pd.read_csv(DATA / "agg_engagement_semaine.csv")

insc = construire_inscriptions_brutes(
    dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement
)
bundle = joblib.load(ML / "model.joblib")
print(f"  inscriptions : {len(insc):,}", flush=True)


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def _prec_at_pct(scores: np.ndarray, labels: np.ndarray, pct: float) -> tuple[float, int]:
    """Précision parmi le top pct% (sans perturbation)."""
    n = len(labels)
    k = max(1, int(round(n * pct)))
    idx = np.argsort(scores)[::-1][:k]
    return float(labels[idx].mean()), k


def _heur_prec_at_pct(
    scores_h: np.ndarray, labels: np.ndarray, pct: float,
    n_jitter: int = N_JITTER, seed: int = GRAINE,
) -> tuple[float, int]:
    """Précision heuristique moyennée sur n_jitter perturbations (neutralise ex-æquo)."""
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
    test_df: pd.DataFrame,
    model,
    feature_columns: list[str],
    top_pcts: list[float],
    n_bootstrap: int,
    graine: int,
) -> dict:
    """
    4 stratégies :
      aleatoire   – ordre aléatoire (espérance = taux de base)
      heuristique – score heuristique (moyenné sur N_JITTER ex-æquo)
      modele      – GB entraîné sur le split courant
      file_action – modèle après exclusion des 20 % en tête selon l'heuristique
                    (simule les étudiants déjà suivis)

    Bootstrap apparié par étudiant ; IC95 percentile ; critère établi :
      IC exclut 0 ET diff_obs ∈ [ic_lo, ic_hi].
    """
    rng_b = np.random.default_rng(graine)
    labels  = test_df["resultat_final"].eq("Withdrawn").astype(int).values
    n       = len(labels)
    taux_ab = labels.mean()

    scores_m = model.predict_proba(construire_matrice_features(test_df, feature_columns))[:, 1]
    scores_h = risque_heuristique(test_df).values

    # file_action : exclure les 20 % en tête selon l'heuristique
    n_excl = max(1, int(round(n * 0.20)))
    excl_idx = np.argsort(scores_h)[::-1][:n_excl]
    scores_fa = scores_m.copy()
    scores_fa[excl_idx] = -1.0

    ids_etudiants    = test_df["id_etudiant"].values
    etudiants_uniques = np.unique(ids_etudiants)

    resultats: dict = {}

    for pct in top_pcts:
        label_pct = f"top_{int(pct*100)}pct"

        # Valeurs observées sur le jeu complet
        prec_m, k_obs = _prec_at_pct(scores_m, labels, pct)
        prec_h, _     = _heur_prec_at_pct(scores_h, labels, pct)
        prec_fa, _    = _prec_at_pct(scores_fa, labels, pct)
        diff_obs       = prec_m - prec_h

        # Bootstrap apparié
        boot_m: list[float]  = []
        boot_h: list[float]  = []
        boot_fa: list[float] = []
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

        # Critère établi : IC exclut 0 ET diff_obs dans [ic_lo, ic_hi]
        exclut_zero  = bool(ic_lo > 0 or ic_hi < 0)
        obs_dans_ic  = bool(ic_lo <= diff_obs <= ic_hi)
        degenere     = not obs_dans_ic
        etabli       = exclut_zero and obs_dans_ic

        resultats[label_pct] = {
            "pct": pct,
            "k_obs": k_obs,
            "n_inscrits_test": int(n),
            "taux_abandon_base": round(float(taux_ab), 4),
            "n_bootstrap_valides": len(boot_m),
            "precision_obs": {
                "aleatoire":   round(float(taux_ab), 4),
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
                "diff_obs":         round(float(diff_obs), 4),
                "ic95_lower":       round(float(ic_lo), 4),
                "ic95_upper":       round(float(ic_hi), 4),
                "ic95_inclut_zero": not exclut_zero,
                "diff_obs_dans_ic": obs_dans_ic,
                "bootstrap_degenere": degenere,
                "etabli":           etabli,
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
# Split aléatoire — modèle DÉPLOYÉ (bundle["model"]) sur le même test set
# Utiliser le modèle déployé garantit l'alignement avec metriques_utilite_top_k.
# ---------------------------------------------------------------------------
print("\n=== Split aleatoire (GroupShuffleSplit 80/20, graine=42) ===", flush=True)
gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(gss.split(insc, groups=insc["id_etudiant"]))
test_al = insc.iloc[test_idx]

X_test = construire_matrice_features(test_al, bundle["feature_columns"])
auc_al = roc_auc_score(
    test_al["resultat_final"].eq("Withdrawn").astype(int),
    bundle["model"].predict_proba(X_test)[:, 1],
)
print(f"  AUC aleatoire : {auc_al:.4f} (reference metrics.json : 0.8254)", flush=True)

resultats_al = _simulation_sur_split(
    test_al, bundle["model"], bundle["feature_columns"], TOP_PCTS, N_BOOTSTRAP, GRAINE,
)

# ---------------------------------------------------------------------------
# Split temporel (entraîné sur 2013, testé sur 2014)
# ---------------------------------------------------------------------------
print("\n=== Split temporel (2013 -> 2014) ===", flush=True)
train_tp = insc[insc["annee"] == 2013]
test_tp  = insc[insc["annee"] == 2014]

X_train_tp = construire_matrice_features(train_tp, bundle["feature_columns"])
y_train_tp = train_tp["resultat_final"].eq("Withdrawn").astype(int)
gb_tp = GradientBoostingClassifier(n_estimators=200, max_depth=4, random_state=42)
gb_tp.fit(X_train_tp, y_train_tp)
X_test_tp = construire_matrice_features(test_tp, bundle["feature_columns"])
auc_tp = roc_auc_score(test_tp["resultat_final"].eq("Withdrawn").astype(int), gb_tp.predict_proba(X_test_tp)[:, 1])
print(f"  AUC temporel : {auc_tp:.4f} (référence metrics.json : 0.7914)", flush=True)

# Test CCC (bootstrap IC95 sur même modèle, populations différentes)
test_sans_ccc = test_tp[test_tp["code_module"] != "CCC"]
proba_all = gb_tp.predict_proba(X_test_tp)[:, 1]
X_sc      = construire_matrice_features(test_sans_ccc, bundle["feature_columns"])
proba_sc  = gb_tp.predict_proba(X_sc)[:, 1]
auc_sc    = roc_auc_score(test_sans_ccc["resultat_final"].eq("Withdrawn").astype(int), proba_sc)

ids_tp     = test_tp["id_etudiant"].values
labels_tp  = test_tp["resultat_final"].eq("Withdrawn").astype(int).values
ids_sc_arr = test_sans_ccc["id_etudiant"].values
labels_sc  = test_sans_ccc["resultat_final"].eq("Withdrawn").astype(int).values

rng_ccc = np.random.default_rng(GRAINE)
diffs_ccc: list[float] = []
for _ in range(N_BOOTSTRAP):
    samp = rng_ccc.choice(np.unique(ids_tp), size=len(np.unique(ids_tp)), replace=True)
    mk   = np.isin(ids_tp,    samp)
    msc  = np.isin(ids_sc_arr, samp)
    lb   = labels_tp[mk]
    lsc  = labels_sc[msc]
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
    "effet non établi (IC inclut 0)" if ccc_inclut_0 else "effet établi (IC exclut 0)",
    flush=True,
)

resultats_tp = _simulation_sur_split(
    test_tp, gb_tp, bundle["feature_columns"], TOP_PCTS, N_BOOTSTRAP, GRAINE,
)

# ---------------------------------------------------------------------------
# Distribution des raisons AVANT / APRÈS sur le top 10 %
# ---------------------------------------------------------------------------
print("\n=== Distribution raisons top 10 % (APRÈS correction) ===", flush=True)
X_all    = construire_matrice_features(insc, bundle["feature_columns"])
probas_all = bundle["model"].predict_proba(X_all)[:, 1]
insc_c   = insc.copy()
insc_c["risk_score"] = probas_all
seuil_top10 = float(np.percentile(probas_all, 90))
top10 = insc_c[insc_c["risk_score"] >= seuil_top10]
n_top10 = len(top10)

# Catégoriser les nouvelles raisons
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
# Mise à jour de metriques_utilite_top_k depuis le modèle déployé (reproductible)
# La valeur stockée (0.9057) fut calculée lors de l'entraînement initial avec
# les données exactes en mémoire. Le pipeline étant mis à jour, on recalcule
# sur le même split reconstruit pour garantir la cohérence avec la simulation.
# ---------------------------------------------------------------------------
print("\n=== Mise a jour metriques_utilite_top_k ===", flush=True)
labels_al = test_al["resultat_final"].eq("Withdrawn").astype(int).values
X_test_al = construire_matrice_features(test_al, bundle["feature_columns"])
probas_al_depl = bundle["model"].predict_proba(X_test_al)[:, 1]
taux_ab_al = labels_al.mean()
n_al = len(labels_al)

lift_data_new: dict = {}
for pct_disp, pct_val in [(5, 0.05), (10, 0.10), (20, 0.20)]:
    k = max(1, int(round(n_al * pct_val)))
    idx_top = np.argsort(probas_al_depl)[::-1][:k]
    prec = float(labels_al[idx_top].mean())
    lift = round(prec / taux_ab_al, 4) if taux_ab_al > 0 else None
    rappel = float(labels_al[idx_top].sum() / labels_al.sum()) if labels_al.sum() > 0 else 0.0
    lift_data_new[f"top_{pct_disp}_pct"] = {
        "k_pct": float(pct_val * 100),
        "n_inscrits": int(k),
        "precision": round(prec, 4),
        "rappel": round(rappel, 4),
        "lift": lift,
    }
    print(f"  top {pct_disp}%: K={k} prec={prec:.4f} lift={lift}", flush=True)

# ---------------------------------------------------------------------------
# Sauvegarde dans metrics.json
# ---------------------------------------------------------------------------
metrics_path = ML / "metrics.json"
with open(metrics_path, encoding="utf-8") as f:
    metrics = json.load(f)

metrics["metriques_utilite_top_k"] = {
    "modele": "gradient_boosting",
    "split": "aleatoire",
    "note": (
        "Recalculé depuis le modèle déployé (bundle/model.joblib) sur le split "
        "GroupShuffleSplit 80/20 reconstruit (graine=42, pipeline actuel). "
        "Référence originale (entraînement initial, pipeline v1) : top_10_pct.precision=0.9057."
    ),
    "lift_data": lift_data_new,
}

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
    "auc_temporel_tout_2014":  round(auc_tp, 4),
    "n_test_tout_2014":        int(len(test_tp)),
    "auc_temporel_sans_ccc":   round(auc_sc, 4),
    "n_test_sans_ccc":         int(len(test_sans_ccc)),
    "diff_auc_obs":            round(diff_ccc_obs, 4),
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
print("Simulation terminée.", flush=True)
