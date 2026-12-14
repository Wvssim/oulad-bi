# STATUT_LIVRAISON — v8 — 2026-12-14

## Ce qui fonctionne

| Composant | Statut | Notes |
|-----------|--------|-------|
| ETL (pandas + dbt) | ✅ OPÉRATIONNEL | 28/28 tests dbt PASS, export idempotent 5/5 |
| DWH PostgreSQL (schéma en étoile) | ✅ OPÉRATIONNEL | fact_resultat 32 593 lignes, 5 dimensions |
| Backend FastAPI | ✅ OPÉRATIONNEL | **25/25 tests pytest PASS**, 8 routes (+/file-action) |
| Frontend React/Vite | ✅ OPÉRATIONNEL | **16/16 tests vitest PASS** (Transparence ×7, Modele ×5, AtRisk ×2, Interventions ×2) |
| Modèle ML Gradient Boosting | ✅ OPÉRATIONNEL | AUC=0.8254 (aléatoire), 0.7914 (temporel) |
| Tableau de bord KPIs | ✅ OPÉRATIONNEL | 5 KPIs, bar chart, TOP 3 modules |
| Liste étudiants (filtres + tri) | ✅ OPÉRATIONNEL | 32 593 inscriptions, tri risque |
| Vue à risque (seuil configurable) | ✅ OPÉRATIONNEL | Filtre dynamique |
| Fiche étudiant (raisons spécifiques) | ✅ OPÉRATIONNEL | Raisons personnalisées (non SHAP global) |
| Création d'interventions | ✅ OPÉRATIONNEL | SQLite, type/note/statut/résultat |
| Vue synthèse interventions | ✅ OPÉRATIONNEL | KPIs statut, liste complète |
| **File d'action hebdomadaire** | ✅ OPÉRATIONNEL | /file-action : seuil + capacité K + CSV export |
| **Transparence du modèle** | ✅ NOUVEAU | /transparence : avertissement non-calibré, AUC, IC95, équité, limites |
| Power BI (4 pages) | ✅ COMPLET | 4 pages en captures (screenshots) dans /analytique |
| Simulation utilité ML | ✅ ARCHIVÉ | metrics.json section simulation_utilite |

## Chiffres clés vérifiés (sorties réelles archivées dans SORTIES_TESTS.txt)

| Mesure | Valeur |
|--------|--------|
| Inscriptions sans note semaines 1-4 | **36,1 %** (11 774 / 32 593) |
| Taux abandon sans note vs avec note | **52,1 % vs 19,3 %** (+32,8 pp) |
| AUC temporel sans module CCC | 0,7972 vs 0,7950 avec CCC |
| Effet CCC : IC95 bootstrap | [−0,0053, +0,0011] → **inclut 0 → non établi** |
| Avantage modèle vs heuristique (prec@pct) | Établi à tous %-seuils (IC95 exclut 0, diff_obs dans IC, 2 splits) |

## Limites honnêtes

- **Power BI embed** : nécessite token valide — l'iframe affiche l'authentification si token expiré.
- **Données OULAD** : Open University 2013-2014 uniquement. Pas de données en temps réel.
- **Modèle** : indice de risque non calibré (non une probabilité), pas de mise à jour en production. AUC 0,79 en validation temporelle.
- **Équité** : écart notable sur tranche 55+ (AUC ≈ 0,74), lié à la faible représentation dans OULAD.
- **Interventions** : SQLite local, pas de base partagée multi-tuteurs.
- **CCC** : l'hypothèse d'un effet pénalisant a été testée (bootstrap IC95) et n'est pas établie statistiquement.

## Pipeline de livraison

- Tests : `pytest backend/tests/ -v` → 25 PASS
- Tests dbt : `dbt test` → 28/28 PASS
- Tests frontend : `vitest run` → 16 PASS
- Métriques ML : `backend/ml/metrics.json`
- Sorties tests : `SORTIES_TESTS.txt`

## Vidéo de démonstration

- Enregistrement bureau : `walkthrough_v2.mp4` (300s, 30fps, 1920×1080)
- Script narration : `docs/NARRATION_VIDEO.md`
- Plan vidéo : `demo/plan_de_la_video.md`
- Sous-titres : `demo/sous_titres.srt`
- Vidéo finale (à compiler) : `demo/demo_oulad.mp4`

## Ce qui n'est PAS dans cette livraison

- Voix off générée (TTS) — délibérément absente
- Données réelles d'étudiants identifiables — OULAD est anonymisé
- Secrets dans le dépôt — `.env.example` uniquement

---

*EMSI Casablanca · DDSI · PFA 2026*
