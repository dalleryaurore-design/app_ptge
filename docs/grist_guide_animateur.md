# Prendre en main le référentiel TERRITEAU (animateur ou animatrice de PTGE)

Tu vois **ton** PTGE et les référentiels nationaux. Les autres PTGE ne sont visibles que dans l'annuaire : nom, bassin, état.

## Ce que tu peux faire

- **Mettre à jour ta fiche** (table PTGE) : structure porteuse, site, étape, dates. Le code national n'est modifiable que par le SGPE.
- **Renseigner une donnée** (volume, type d'exploitation, filière, coût d'un levier, hypothèse). Pour chaque valeur, indique toujours :
  - la **source** ;
  - l'**année** ;
  - le **statut de la donnée** : observée, locale, régionale, nationale ou estimation.

  Une estimation n'est jamais présentée comme une observation.
- **Valider**, si ton compte en a le droit : passer le *statut de validation* à « validé » après décision de l'instance, et noter l'instance et la date.
- **Corriger une valeur validée** : on ne la modifie pas. Ajoute une nouvelle ligne :
  - colonne *Remplace* = l'ancienne ligne ;
  - *Version* + 1 ;
  - statut « proposé ».

  Après validation, l'ancienne ligne passe à « obsolète ». L'historique est conservé et une ancienne simulation reste reproductible.
- **Déposer un livrable** (table Livrables) : type, étape, titre, date, lien ou fichier.

## Les volumes : ne pas les confondre

| Nature | Ce que c'est |
|---|---|
| prélevable | ce que le milieu peut fournir (étude volumes prélevables) |
| autorisé | ce que l'AUP ou l'arrêté permet |
| alloué | ce que l'OUGC répartit entre irrigants |
| prélevé | ce qui a été pompé (déclarations, BNPE) |
| consommé | ce qui ne retourne pas au milieu |

Saisir toujours en **m³** ; la colonne Mm³ se calcule seule.

## Ouvrir ton PTGE dans TERRITEAU

Sur ta fiche, la colonne *URL TERRITEAU* ouvre l'application sur ton territoire. Ce qui se passe ensuite :
- L'application vérifie tes droits ; le lien seul ne donne aucun accès.
- Les données que tu as saisies remplacent les valeurs par défaut. Ce qui manque est complété par des références nationales, signalées comme telles.
- Les scénarios créés en séance AGORA sont enregistrés comme « exploratoires » et ne remplacent jamais le scénario de référence.

*(Ce lien fonctionnera quand la connexion entre l'application et le référentiel, phase 3, sera en service.)*
