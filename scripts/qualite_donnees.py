"""Controles qualite des donnees sur les CSV exportes du DWH.

Verifie : non-nullite, unicite des cles, integrite referentielle,
bornes des valeurs, taux de valeurs manquantes, reconciliation avec les KPI.

Usage : python scripts/qualite_donnees.py
Sortie : QUALITE_DONNEES.md (a la racine du depot)
"""

from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "backend" / "data"
SORTIE = ROOT / "QUALITE_DONNEES.md"

lignes: list[str] = []
erreurs: list[str] = []
avertissements: list[str] = []


def titre(t: str) -> None:
    lignes.append(f"\n## {t}\n")


def sous_titre(t: str) -> None:
    lignes.append(f"\n### {t}\n")


def ok(msg: str) -> None:
    lignes.append(f"- ✅ {msg}")


def ko(msg: str) -> None:
    lignes.append(f"- ❌ {msg}")
    erreurs.append(msg)


def warn(msg: str) -> None:
    lignes.append(f"- ⚠️  {msg}")
    avertissements.append(msg)


def info(msg: str) -> None:
    lignes.append(f"- ℹ️  {msg}")


# ---------------------------------------------------------------------------
# Chargement
# ---------------------------------------------------------------------------

print("Chargement des CSV...")
dim_etudiant = pd.read_csv(DATA_DIR / "dim_etudiant.csv")
dim_module = pd.read_csv(DATA_DIR / "dim_module.csv")
fact_resultat = pd.read_csv(DATA_DIR / "fact_resultat.csv")
fact_evaluation = pd.read_csv(DATA_DIR / "fact_evaluation.csv")
agg_engagement = pd.read_csv(DATA_DIR / "agg_engagement_semaine.csv")

# ---------------------------------------------------------------------------
# En-tete
# ---------------------------------------------------------------------------
lignes.append(f"# Controles qualite des donnees — OULAD\n")
lignes.append(f"Genere le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} par `scripts/qualite_donnees.py`\n")

# ---------------------------------------------------------------------------
# 1. Nombre de lignes
# ---------------------------------------------------------------------------
titre("1. Nombre de lignes par table (CSV exportes)")

tables = {
    "dim_etudiant": dim_etudiant,
    "dim_module": dim_module,
    "fact_resultat": fact_resultat,
    "fact_evaluation": fact_evaluation,
    "agg_engagement_semaine": agg_engagement,
}
for nom, df in tables.items():
    info(f"`{nom}` : {len(df):,} lignes, {len(df.columns)} colonnes")

# ---------------------------------------------------------------------------
# 2. KPI de reference
# ---------------------------------------------------------------------------
titre("2. Reconciliation avec les KPI de reference")

n_etudiants = dim_etudiant["id_etudiant"].nunique()
n_inscriptions = len(fact_resultat)
repartition = fact_resultat["resultat_final"].value_counts().to_dict()
n_total = len(fact_resultat)
taux_reussite = (repartition.get("Pass", 0) + repartition.get("Distinction", 0)) / n_total
taux_abandon = repartition.get("Withdrawn", 0) / n_total
taux_echec = repartition.get("Fail", 0) / n_total

REFS = {
    "nb_etudiants": (n_etudiants, 28785),
    "nb_inscriptions": (n_inscriptions, 32593),
    "taux_reussite": (round(taux_reussite * 100, 2), 47.20),
    "taux_abandon": (round(taux_abandon * 100, 2), 31.16),
    "taux_echec": (round(taux_echec * 100, 2), 21.64),
}
for nom, (val, ref) in REFS.items():
    if val == ref:
        ok(f"`{nom}` = {val} (reference : {ref}) — CONFORME")
    else:
        ko(f"`{nom}` = {val} (reference attendue : {ref}) — ECART DETECTE")

repartition_ref = {"Pass": 12361, "Withdrawn": 10156, "Fail": 7052, "Distinction": 3024}
for cat, ref in repartition_ref.items():
    n = repartition.get(cat, 0)
    if n == ref:
        ok(f"  `{cat}` : {n} inscriptions — CONFORME")
    else:
        ko(f"  `{cat}` : {n} vs {ref} attendu — ECART")

# ---------------------------------------------------------------------------
# 3. Non-nullite des cles primaires
# ---------------------------------------------------------------------------
titre("3. Non-nullite des cles primaires")

cles = {
    "dim_etudiant.id_etudiant": dim_etudiant["id_etudiant"],
    "dim_module.id_module_presentation": dim_module["id_module_presentation"],
    "fact_resultat.id_resultat": fact_resultat["id_resultat"],
    "fact_resultat.id_etudiant": fact_resultat["id_etudiant"],
    "fact_resultat.id_module_presentation": fact_resultat["id_module_presentation"],
    "fact_evaluation.id_etudiant": fact_evaluation["id_etudiant"],
    "agg_engagement_semaine.id_etudiant": agg_engagement["id_etudiant"],
}
for nom, serie in cles.items():
    n_null = serie.isna().sum()
    if n_null == 0:
        ok(f"`{nom}` : aucune valeur nulle")
    else:
        ko(f"`{nom}` : {n_null} valeurs nulles")

# ---------------------------------------------------------------------------
# 4. Unicite des cles
# ---------------------------------------------------------------------------
titre("4. Unicite des cles")

unicite = {
    "dim_etudiant.id_etudiant": dim_etudiant["id_etudiant"],
    "dim_module.id_module_presentation": dim_module["id_module_presentation"],
    "fact_resultat.id_resultat": fact_resultat["id_resultat"],
}
for nom, serie in unicite.items():
    n_doublons = serie.duplicated().sum()
    if n_doublons == 0:
        ok(f"`{nom}` : {len(serie)} valeurs toutes uniques")
    else:
        ko(f"`{nom}` : {n_doublons} doublons detectes")

# Unicite inscription (etudiant x module)
n_doublons_insc = fact_resultat.duplicated(["id_etudiant", "id_module_presentation"]).sum()
if n_doublons_insc == 0:
    ok("`fact_resultat.(id_etudiant, id_module_presentation)` : toutes uniques")
else:
    ko(f"`fact_resultat.(id_etudiant, id_module_presentation)` : {n_doublons_insc} doublons")

# ---------------------------------------------------------------------------
# 5. Integrite referentielle
# ---------------------------------------------------------------------------
titre("5. Integrite referentielle")

ids_etudiant_dim = set(dim_etudiant["id_etudiant"])
ids_module_dim = set(dim_module["id_module_presentation"])

# fact_resultat -> dim_etudiant
orphelins_etu = fact_resultat[~fact_resultat["id_etudiant"].isin(ids_etudiant_dim)]
if len(orphelins_etu) == 0:
    ok(f"`fact_resultat.id_etudiant` → `dim_etudiant` : aucun orphelin")
else:
    ko(f"`fact_resultat.id_etudiant` → `dim_etudiant` : {len(orphelins_etu)} orphelins")

# fact_resultat -> dim_module
orphelins_mod = fact_resultat[~fact_resultat["id_module_presentation"].isin(ids_module_dim)]
if len(orphelins_mod) == 0:
    ok(f"`fact_resultat.id_module_presentation` → `dim_module` : aucun orphelin")
else:
    ko(f"`fact_resultat.id_module_presentation` → `dim_module` : {len(orphelins_mod)} orphelins")

# fact_evaluation -> fact_resultat
ids_insc = set(zip(fact_resultat["id_etudiant"], fact_resultat["id_module_presentation"]))
paires_eval = set(zip(fact_evaluation["id_etudiant"], fact_evaluation["id_module_presentation"]))
orphelins_eval = paires_eval - ids_insc
if len(orphelins_eval) == 0:
    ok(f"`fact_evaluation.(id_etudiant, id_module_presentation)` → `fact_resultat` : aucun orphelin")
else:
    warn(f"`fact_evaluation` : {len(orphelins_eval)} paires (etudiant, module) absentes de `fact_resultat`")

# agg_engagement -> fact_resultat
paires_eng = set(zip(agg_engagement["id_etudiant"], agg_engagement["id_module_presentation"]))
orphelins_eng = paires_eng - ids_insc
if len(orphelins_eng) == 0:
    ok(f"`agg_engagement_semaine.(id_etudiant, id_module_presentation)` → `fact_resultat` : aucun orphelin")
else:
    warn(f"`agg_engagement_semaine` : {len(orphelins_eng)} paires absentes de `fact_resultat`")

# ---------------------------------------------------------------------------
# 6. Bornes des valeurs
# ---------------------------------------------------------------------------
titre("6. Bornes des valeurs")

# fact_resultat.resultat_final
valeurs_valides = {"Pass", "Fail", "Withdrawn", "Distinction"}
valeurs_inconnues = set(fact_resultat["resultat_final"].dropna().unique()) - valeurs_valides
if not valeurs_inconnues:
    ok(f"`fact_resultat.resultat_final` : {sorted(fact_resultat['resultat_final'].unique())} — toutes valides")
else:
    ko(f"`fact_resultat.resultat_final` : valeurs inconnues = {valeurs_inconnues}")

# fact_evaluation.score
score_min = fact_evaluation["score"].min()
score_max = fact_evaluation["score"].max()
if score_min >= 0:
    ok(f"`fact_evaluation.score` : min={score_min:.2f}, max={score_max:.2f} — tous >= 0")
else:
    ko(f"`fact_evaluation.score` : min={score_min:.2f} — valeurs negatives")

# agg_engagement.semaine
sem_min = agg_engagement["semaine"].min()
sem_max = agg_engagement["semaine"].max()
info(f"`agg_engagement_semaine.semaine` : min={sem_min}, max={sem_max}")
if sem_min >= 1:
    ok(f"  Semaines >= 1 : conforme")
else:
    warn(f"  Semaines < 1 : {(agg_engagement['semaine'] < 1).sum()} lignes")

# agg_engagement.total_clics
clics_neg = (agg_engagement["total_clics"] < 0).sum()
if clics_neg == 0:
    ok(f"`agg_engagement_semaine.total_clics` : aucune valeur negative")
else:
    ko(f"`agg_engagement_semaine.total_clics` : {clics_neg} valeurs negatives")

# dim_module.annee
annees = sorted(dim_module["annee"].unique())
if set(annees) == {2013, 2014}:
    ok(f"`dim_module.annee` : {annees} — conforme (2013 et 2014)")
else:
    warn(f"`dim_module.annee` : valeurs trouvees = {annees}")

# ---------------------------------------------------------------------------
# 7. Taux de valeurs manquantes
# ---------------------------------------------------------------------------
titre("7. Taux de valeurs manquantes (principales colonnes)")

colonnes_audit = {
    "fact_resultat": fact_resultat[["resultat_final", "imd_band", "age_band", "region",
                                   "highest_education", "nb_tentatives_precedentes", "credits_etudies"]],
    "dim_etudiant": dim_etudiant[["genre", "situation_handicap"]],
}
for table_nom, df_subset in colonnes_audit.items():
    sous_titre(f"Table `{table_nom}`")
    for col in df_subset.columns:
        n_null = df_subset[col].isna().sum()
        taux = n_null / len(df_subset) * 100
        if n_null == 0:
            ok(f"`{col}` : 0 manquant (0.00 %)")
        elif taux < 5:
            warn(f"`{col}` : {n_null:,} manquants ({taux:.2f} %) — acceptable")
        else:
            ko(f"`{col}` : {n_null:,} manquants ({taux:.2f} %) — ELEVE")

# imd_band : valeur '?' compte comme manquante
n_imd_q = (fact_resultat["imd_band"] == "?").sum()
if n_imd_q > 0:
    warn(f"`fact_resultat.imd_band` : {n_imd_q} valeurs '?' (IMD inconnu) traitees comme manquantes dans le modele")

# ---------------------------------------------------------------------------
# 8. Idempotence ETL
# ---------------------------------------------------------------------------
titre("8. Idempotence de l'ETL")
lignes.append("""
Le pipeline ETL (DWH PostgreSQL → CSV) repose sur `scripts/export_dwh_snapshot.py`
qui effectue un `SELECT *` sur chaque table du schema `dwh`.
L'idempotence n'a **pas** pu etre testee automatiquement car le conteneur Docker
PostgreSQL (`oulad-postgres`) n'est pas en cours d'execution lors de ce controle
(Docker Desktop inaccessible sur cet environnement).

**Comportement attendu** : chaque execution de `export_dwh_snapshot.py` ecrase les
CSV precedents avec les memes donnees si le DWH n'a pas change — idempotent par
construction (pas d'append, remplacement complet).
""")

# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------
titre("9. Resume")
n_ok = sum(1 for l in lignes if "✅" in l)
n_ko = len(erreurs)
n_warn = len(avertissements)
lignes.append(f"- **{n_ok} controles passes** ✅")
lignes.append(f"- **{n_warn} avertissements** ⚠️")
lignes.append(f"- **{n_ko} echecs** ❌")
if n_ko == 0:
    lignes.append("\n**Conclusion : toutes les verifications critiques sont passees.**")
else:
    lignes.append(f"\n**Conclusion : {n_ko} echec(s) a corriger.**")
    for e in erreurs:
        lignes.append(f"  - {e}")

# ---------------------------------------------------------------------------
# Ecriture
# ---------------------------------------------------------------------------
SORTIE.write_text("\n".join(lignes), encoding="utf-8")
print(f"\nRapport ecrit : {SORTIE}")
print(f"  {n_ok} OK | {n_warn} avertissements | {n_ko} echecs")

if n_ko > 0:
    sys.exit(1)
