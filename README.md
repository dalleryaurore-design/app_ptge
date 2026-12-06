# TERRITEAU – prototype

Outil d'aide à la décision pour les projets de territoire pour la gestion de l'eau (PTGE).

- **AG-EAU-RA** (concertation) est le point d'entrée de l'animateur. Il couvre le tableau de bord de la démarche, la préparation des ateliers (8 types), la séance (comparer, comprendre, sujets en discussion, variante en direct), la répartition de l'eau, le registre et le compte rendu.
- **ANALYSE** (analyse) est l'espace du bureau d'études, en mode simplifié ou expert. Il couvre le projet, le diagnostic, la typologie, les hypothèses et la référence, les leviers et scénarios, les analyses et le rapport.

> **Territoires** : **Garonne Amont** (données publiques assemblées, document de travail : typologie à valider, courbes rendement-volume provisoires CropWat en attendant OPTIRRIG) est chargé par défaut. Le « Val de Lise » est un territoire **fictif** de démonstration (`TERRITEAU_TERRITOIRE=demo`).

## Lancer en local

```
pip install -r requirements.txt
python app.py              # puis ouvrir http://127.0.0.1:5050
python tests/test_moteur.py
```

En local, le registre du projet (séances, contestations, propositions, journal) est écrit dans `etat/projet_<territoire>.json` (non versionné).

## Déployer sur Render

1. Render › New › Blueprint › ce dépôt (`render.yaml`).
2. Saisir dans Render les variables secrètes : `MOT_DE_PASSE` (modification du projet ; la consultation reste libre), `GRIST_API_KEY` (Grist › Profil › API) et `GRIST_DOC_ID` (document « TERRITEAU – registres des projets », tables `Registres` et `Journal`).
3. Le registre est alors enregistré dans Grist : il survit aux redémarrages de Render, et le journal des actions se lit dans Grist.

Aucune clé ni mot de passe ne doit être écrit dans le dépôt. Les données de calcul volumineuses et les livrables Word/PDF ne sont pas versionnés : ils se régénèrent avec `outils/` et `docs/livrables/generer_*.py`.

## Organisation

| Dossier ou fichier | Rôle |
|---|---|
| `app.py` | Application Flask : routes AG-EAU-RA et ANALYSE, API de recalcul, export |
| `moteur/courbes.py` | Courbes rendement-volume : abaques OPTIRRIG, ou à défaut courbe à 3 points (Y0, Ymax, V95). Réutilisable dans app_cout_irrigation_v3 |
| `moteur/exploitation.py` | Exploitation type : allocation de l'eau par tranches de 10 mm, comptes (marge, EBE, revenu, VA) |
| `moteur/repartition.py` | Règles de répartition, plancher, réallocation, indicateurs d'équité |
| `moteur/scenario.py` | Contexte (référence), simulation par année type, coûts des actions, VAN, coût public, coût par m³, sensibilité |
| `moteur/amc.py` | Multicritère : critères séparés, classements par collège, scénarios non dominés (pas de score global) |
| `moteur/service.py` | Assemblage des résultats pour les écrans, avec cache |
| `moteur/etat.py` | Registre du projet (valeurs locales, contestations, propositions, séances, journal) dans `etat/projet.json` |
| `moteur/textes.py` | Statuts des données, explications à trois niveaux, types d'ateliers |
| `moteur/export_excel.py` | Export Excel avec formules (marge, EBE, revenu, VAN) |
| `donnees/territoire_demo.json` | Jeu de données fictif complet |
| `donnees/abaques/` | Abaques OPTIRRIG au format table longue (`culture;sol;annee_type;strategie;saison;volume_mm;rendement`). Le fichier fourni est fictif : `generer_abaque_demo.py` |
| `docs/captures/` | Captures d'écran utilisées dans la spécification |

## Limites du prototype

- Les résultats sont calculés en régime établi, à l'horizon choisi.
- L'hydrologie est un bilan de volumes. MAELIA n'est pas appelé : ses résultats peuvent seulement être importés (V2).
- La règle « stades critiques » est décrite mais pas calculée (V2).
- Le PDF passe par la fonction d'impression du navigateur.
- Il n'y a ni comptes ni droits.
