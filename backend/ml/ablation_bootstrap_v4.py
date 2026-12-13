"""
Ablation et bootstrap v4 sur le pipeline EXACT du modele deploye.
Importe depuis train_dropout_model_v2.py : aucune reecriture du pipeline.
Sorties brutes sur stdout (capturer vers SORTIES_TESTS.txt).
"""
from __future__ import annotations

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupShuffleSplit

warnings.filterwarnings("ignore")

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(Path(__file__).parent))

from app.config import MODEL_PATH  # noqa: E402
from train_dropout_model_v2 import (  # noqa: E402
    GRAINE,
    charger_csvs,
    construire_features,
    construire_inscriptions,
    evaluer_modele,
    lift_top_k,
    score_heuristique,
)

GROUPES_SENSIBLES = {
    "genre":             ["genre_"],
    "age_band":          ["age_band_"],
    "imd_band":          ["imd_band_"],
    "region":            ["region_"],
    "highest_education": ["highest_education_"],
}

IMD_BINS_FPR = ["0-10%", "90-100%"]


def drop_cols(X: np.ndarray, feat_cols: list[str], prefixes: list[str]) -> np.ndarray:
    keep = np.array([not any(c.startswith(p) for p in prefixes) for c in feat_cols])
    return X[:, keep]


def fpr_imd(proba: np.ndarray, y: np.ndarray, imd_vals: np.ndarray) -> dict:
    res = {}
    for band in IMD_BINS_FPR:
        m = (imd_vals == band)
        if m.sum() < 5:
            res[band] = None
            continue
        pred = (proba[m] >= 0.5).astype(int)
        y_m = y[m]
        fp = int(((pred == 1) & (y_m == 0)).sum())
        tn = int(((pred == 0) & (y_m == 0)).sum())
        res[band] = round(float(fp / max(1, fp + tn)), 4)
    return res


def run_ablation(
    X_tr: np.ndarray, X_te: np.ndarray,
    y_tr: np.ndarray, y_te: np.ndarray,
    df_te, feat_cols: list[str], label: str
) -> dict:
    print(f"\n  -- {label} --")
    imd_vals = df_te["imd_band"].fillna("manquant").values

    gb_ref = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
    gb_ref.fit(X_tr, y_tr)
    prob_ref = gb_ref.predict_proba(X_te)[:, 1]

    m_ref = evaluer_modele("reference", prob_ref, y_te)
    l5   = lift_top_k(prob_ref, y_te, 0.05)
    l10  = lift_top_k(prob_ref, y_te, 0.10)
    l20  = lift_top_k(prob_ref, y_te, 0.20)
    fpr_ref = fpr_imd(prob_ref, y_te, imd_vals)

    print(f"    reference               : AUC={m_ref['auc']:.4f} | Brier={m_ref['brier']:.4f} | "
          f"Lift5%={l5['lift']:.4f} | Lift10%={l10['lift']:.4f} | Lift20%={l20['lift']:.4f}")
    print(f"      FPR IMD 0-10%={fpr_ref.get('0-10%')} | FPR IMD 90-100%={fpr_ref.get('90-100%')}")

    res: dict = {
        "reference": {
            "auc": m_ref["auc"], "f1": m_ref["f1"], "brier": m_ref["brier"],
            "lift5": l5["lift"], "lift10": l10["lift"], "lift20": l20["lift"],
            "fpr_imd_0_10": fpr_ref.get("0-10%"),
            "fpr_imd_90_100": fpr_ref.get("90-100%"),
        }
    }

    groupes = list(GROUPES_SENSIBLES.items())
    prefixes_toutes = [p for pfxs in GROUPES_SENSIBLES.values() for p in pfxs]
    groupes.append(("TOUTES", prefixes_toutes))

    for nom, pfxs in groupes:
        X_tr_a = drop_cols(X_tr, feat_cols, pfxs)
        X_te_a = drop_cols(X_te, feat_cols, pfxs)

        gb_a = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
        gb_a.fit(X_tr_a, y_tr)
        prob_a = gb_a.predict_proba(X_te_a)[:, 1]

        m_a = evaluer_modele(f"sans_{nom}", prob_a, y_te)
        la5  = lift_top_k(prob_a, y_te, 0.05)
        la10 = lift_top_k(prob_a, y_te, 0.10)
        la20 = lift_top_k(prob_a, y_te, 0.20)
        fpr_a = fpr_imd(prob_a, y_te, imd_vals)
        d_auc = round(m_a["auc"] - m_ref["auc"], 4)

        sign = "+" if d_auc >= 0 else ""
        print(f"    sans {nom:20s}: AUC={m_a['auc']:.4f} | Brier={m_a['brier']:.4f} | "
              f"Lift5%={la5['lift']:.4f} | Lift10%={la10['lift']:.4f} | Lift20%={la20['lift']:.4f} | "
              f"dAUC={sign}{d_auc:.4f}")
        print(f"      FPR IMD 0-10%={fpr_a.get('0-10%')} | FPR IMD 90-100%={fpr_a.get('90-100%')}")

        res[f"sans_{nom}"] = {
            "auc": m_a["auc"], "f1": m_a["f1"], "brier": m_a["brier"],
            "lift5": la5["lift"], "lift10": la10["lift"], "lift20": la20["lift"],
            "d_auc": d_auc,
            "fpr_imd_0_10": fpr_a.get("0-10%"),
            "fpr_imd_90_100": fpr_a.get("90-100%"),
        }

    return res


def run_bootstrap(
    X_tr: np.ndarray, X_te: np.ndarray,
    y_tr: np.ndarray, y_te: np.ndarray,
    df_te, label: str, n_boot: int = 1000
) -> dict:
    print(f"\n  -- {label} --")

    gb = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
    gb.fit(X_tr, y_tr)
    prob_m = gb.predict_proba(X_te)[:, 1]
    prob_h = score_heuristique(df_te)

    ids = df_te["id_etudiant"].values
    ids_uniques = np.unique(ids)

    student_idx: dict = {}
    for i, sid in enumerate(ids):
        student_idx.setdefault(int(sid), []).append(i)

    rng = np.random.default_rng(GRAINE)

    auc_m_boot: list[float] = []
    auc_diff_boot: list[float] = []
    lift10_boot: list[float] = []
    valides = 0

    for _ in range(n_boot):
        s_ids = rng.choice(ids_uniques, size=len(ids_uniques), replace=True)
        indices = np.concatenate([student_idx[int(sid)] for sid in s_ids])
        y_b = y_te[indices]
        if len(np.unique(y_b)) < 2:
            continue
        pm_b = prob_m[indices]
        ph_b = prob_h[indices]
        try:
            auc_m = float(roc_auc_score(y_b, pm_b))
            auc_h = float(roc_auc_score(y_b, ph_b))
            l10   = float(lift_top_k(pm_b, y_b, 0.10)["lift"])
            auc_m_boot.append(auc_m)
            auc_diff_boot.append(auc_m - auc_h)
            lift10_boot.append(l10)
            valides += 1
        except Exception:
            continue

    am = np.array(auc_m_boot)
    ad = np.array(auc_diff_boot)
    al = np.array(lift10_boot)

    auc_obs  = round(float(roc_auc_score(y_te, prob_m)), 4)
    diff_obs = round(float(roc_auc_score(y_te, prob_m) - roc_auc_score(y_te, prob_h)), 4)
    l10_obs  = round(float(lift_top_k(prob_m, y_te, 0.10)["lift"]), 4)

    ic_auc  = [round(float(np.percentile(am, 2.5)), 4), round(float(np.percentile(am, 97.5)), 4)]
    ic_diff = [round(float(np.percentile(ad, 2.5)), 4), round(float(np.percentile(ad, 97.5)), 4)]
    ic_l10  = [round(float(np.percentile(al, 2.5)), 4), round(float(np.percentile(al, 97.5)), 4)]

    inclut_zero = bool(ic_diff[0] <= 0 <= ic_diff[1])

    print(f"    n_etudiants_test  = {len(ids_uniques)}")
    print(f"    resamples valides = {valides} / {n_boot}")
    print(f"    AUC obs           = {auc_obs:.4f} | IC95%=[{ic_auc[0]:.4f}, {ic_auc[1]:.4f}]")
    print(f"    Lift10% obs       = {l10_obs:.4f} | IC95%=[{ic_l10[0]:.4f}, {ic_l10[1]:.4f}]")
    print(f"    dAUC (mod-heur) obs = {diff_obs:.4f} | IC95%=[{ic_diff[0]:.4f}, {ic_diff[1]:.4f}]")
    print(f"    IC diff inclut 0  = {'OUI' if inclut_zero else 'NON'}")

    return {
        "auc_obs": auc_obs, "ic95_auc": ic_auc,
        "lift10_obs": l10_obs, "ic95_lift10": ic_l10,
        "diff_auc_obs": diff_obs, "ic95_diff_auc": ic_diff,
        "diff_inclut_zero": inclut_zero,
        "n_resamples_valides": valides,
        "n_etudiants_test": int(len(ids_uniques)),
    }


def main() -> None:
    print("=== Ablation et bootstrap v4 — pipeline EXACT du modele deploye ===")
    print(f"    Imports  : train_dropout_model_v2 (charger_csvs, construire_inscriptions,")
    print(f"               construire_features, evaluer_modele, lift_top_k, score_heuristique)")
    print(f"    Modele   : GradientBoostingClassifier(random_state={GRAINE}, n_estimators=200, max_depth=4)")
    print(f"    Bootstrap: 1000 resamples par etudiant, graine={GRAINE}")
    print()

    # 0. Chargement
    print("0. Chargement (memes CSV que le modele deploye)...")
    dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement = charger_csvs()
    df_full = construire_inscriptions(
        dim_etudiant, dim_module, fact_resultat, fact_evaluation, agg_engagement,
        semaine_max=4, jour_max=28,
    )
    X_full, y_full, feat_cols = construire_features(df_full)
    X_arr = X_full.values
    y_arr = y_full.values
    ids_arr = df_full["id_etudiant"].values
    print(f"   {len(df_full)} inscriptions | {len(feat_cols)} features | taux_abandon={y_arr.mean():.4f}")
    print(f"   Features encodees (premiers 5) : {feat_cols[:5]}")

    # 1. Splits
    decoupeur = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=GRAINE)
    idx_tr, idx_te = next(decoupeur.split(X_arr, y_arr, groups=ids_arr))

    masque_2013 = (df_full["annee"] == 2013).values
    masque_2014 = (df_full["annee"] == 2014).values

    splits = {
        "aleatoire": {
            "X_tr": X_arr[idx_tr],   "X_te": X_arr[idx_te],
            "y_tr": y_arr[idx_tr],   "y_te": y_arr[idx_te],
            "df_te": df_full.iloc[idx_te].reset_index(drop=True),
        },
        "temporel": {
            "X_tr": X_arr[masque_2013], "X_te": X_arr[masque_2014],
            "y_tr": y_arr[masque_2013], "y_te": y_arr[masque_2014],
            "df_te": df_full[masque_2014].reset_index(drop=True),
        },
    }

    # 2. Verification AUC de reference (prerequis absolu)
    print("\n1. VERIFICATION AUC DE REFERENCE (prerequis)")
    auc_check: dict[str, float] = {}
    for proto, sp in splits.items():
        gb = GradientBoostingClassifier(random_state=GRAINE, n_estimators=200, max_depth=4)
        gb.fit(sp["X_tr"], sp["y_tr"])
        prob = gb.predict_proba(sp["X_te"])[:, 1]
        auc_check[proto] = round(float(roc_auc_score(sp["y_te"], prob)), 4)
        print(f"   AUC {proto:10s} = {auc_check[proto]:.4f}")

    REF = {"aleatoire": 0.8254, "temporel": 0.7914}
    echecs = [(k, v, REF[k]) for k, v in auc_check.items() if v != REF[k]]
    if echecs:
        print("\n   STOP — AUC de reference NON reproduite :")
        for k, got, exp in echecs:
            print(f"     {k}: obtenu={got:.4f}, attendu={exp:.4f}")
        print("   Verifier que train_dropout_model_v2.py et les CSV n'ont pas change.")
        sys.exit(1)
    print("   OK — AUC aleatoire=0.8254 et temporel=0.7914 reproduites exactement.")

    # 3. Ablation
    print("\n=== 2. ABLATION DES VARIABLES SENSIBLES ===")
    print("    Methode : retirer chaque groupe de colonnes pd.get_dummies, reentraine GB")
    ablation_res: dict = {}
    for proto, sp in splits.items():
        ablation_res[proto] = run_ablation(
            sp["X_tr"], sp["X_te"], sp["y_tr"], sp["y_te"],
            sp["df_te"], feat_cols, proto
        )

    # 4. Bootstrap
    print(f"\n=== 3. BOOTSTRAP CI (n=1000, par etudiant, graine={GRAINE}) ===")
    print("    Methode : bootstrap percentile, resample des etudiants du jeu de test")
    bootstrap_res: dict = {}
    for proto, sp in splits.items():
        bootstrap_res[proto] = run_bootstrap(
            sp["X_tr"], sp["X_te"], sp["y_tr"], sp["y_te"],
            sp["df_te"], proto, n_boot=1000
        )

    # 5. Mise a jour metrics.json
    print("\n4. Mise a jour metrics.json...")
    metrics_path = Path(__file__).parent / "metrics.json"
    with open(metrics_path, encoding="utf-8") as f:
        metrics = json.load(f)

    metrics["ablation_v4"] = ablation_res
    metrics["bootstrap_v4"] = bootstrap_res

    class _NpEnc(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, np.integer): return int(obj)
            if isinstance(obj, np.floating): return float(obj)
            if isinstance(obj, np.ndarray): return obj.tolist()
            if isinstance(obj, (np.bool_,)): return bool(obj)
            return super().default(obj)

    metrics_path.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False, cls=_NpEnc),
        encoding="utf-8"
    )
    print(f"   metrics.json mis a jour : cles 'ablation_v4' et 'bootstrap_v4' ajoutees")

    print("\n=== TERMINE — ablation_bootstrap_v4.py ===")


if __name__ == "__main__":
    main()
