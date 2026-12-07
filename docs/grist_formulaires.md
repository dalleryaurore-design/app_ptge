# Formulaires de collecte du référentiel TERRITEAU

Les formulaires Grist se créent **dans l'interface de Grist** : l'API ne sait pas encore en ajouter. Tout ce qui les entoure est déjà en place.

## Ce qui est déjà en place

- **Règles d'accès.** Une personne qui répond par le lien public peut seulement **ajouter** une ligne dans la table du formulaire. Elle ne peut :
  - ni lire les données ;
  - ni modifier ou supprimer une ligne ;
  - ni créer une ligne « validée ».

  Pour remplir la liste déroulante des PTGE, elle voit le nom et le code de chaque PTGE, mais pas les contacts.
- **Statut par défaut.** Toute nouvelle ligne arrive avec le statut de validation **« à vérifier »**. L'animateur ou l'animatrice la contrôle, complète les liens (sous-bassin, OUGC, type d'exploitation), puis la passe à « proposé » ou « validé ».
- **Identifiant de PTGE.** Choisir un PTGE dans le formulaire ne donne aucun droit, conformément au cahier des charges : la réponse reste à vérifier par une personne habilitée sur ce PTGE.

Les listes de sous-bassins, d'OUGC et de types ne sont pas proposées dans les formulaires publics : il faudrait rendre ces tables lisibles par toute personne disposant du lien. Le répondant les précise dans le commentaire, et l'animateur fait le lien en vérifiant.

## Créer un formulaire (environ 2 minutes chacun)

1. Dans le document, cliquer sur **+ Nouveau**, puis **Ajouter une page**.
2. Choisir le widget **Formulaire**, puis la table indiquée ci-dessous, et valider.
3. Dans le panneau de droite, ne garder que les champs listés, dans l'ordre indiqué. Pour chaque champ marqué « obligatoire », cocher **Requis**.
4. Renommer la page, par exemple « Formulaire – Volumes d'eau ».
5. Cliquer sur **Publier**, puis **Partager**, et copier le lien.

## Les cinq formulaires prioritaires

| # | Formulaire | Table | Champs, dans l'ordre (* = obligatoire) |
|---|---|---|---|
| 1 | Volumes d'eau | `Volumes` | PTGE*, Nature*, Usage*, Origine ressource, Periode*, Annee*, Volume m3*, Statut donnee*, Source detail*, Auteur*, Commentaire (sous-bassin, OUGC, masse d'eau) |
| 2 | Données agricoles | `Types_exploitation` | PTGE*, Nom*, Nombre exploitations, SAU, Surface irriguee, Sols, Acces eau, Materiel, Efficience, Ateliers elevage, Annee reference*, Statut donnee*, Source detail*, Auteur*, Commentaire |
| 3 | Références économiques | `Economie_types` | PTGE*, OTEX, Annee*, Produit, Charges, Marge brute, EBE, Revenu disponible, VA, Aides, Annuites, UTA, Statut donnee*, Source detail*, Auteur*, Commentaire (type d'exploitation concerné) |
| 4 | Infrastructures | `Infrastructures` | PTGE*, Nom*, Type*, Gestionnaire, Capacite m3, Volume mobilisable m3, Investissement initial, Annee investissement, Duree vie, Cout fonctionnement annuel, Cout energie, Cout renouvellement, Financement public, Contribution usagers, Statut donnee*, Source detail*, Auteur* |
| 5 | Dépôt d'un livrable | `Livrables` | PTGE*, Type*, Etape, Titre*, Date, Auteur ou bureau etudes, URL, Fichier (si Grist le propose pour les formulaires), Commentaire |

Points d'attention :
- **Volumes.** Le volume se saisit **en m³**, jamais en Mm³. Mettre dans la description du champ : « en m³ (1 Mm³ = 1 000 000 m³) ».
- **Statut de la donnée.** Il est obligatoire, car une estimation ne doit jamais passer pour une observation.

## Afficher les formulaires dans TERRITEAU

Les liens apparaissent dans ANALYSE > « Données et territoire », dans l'encadré « Compléter le référentiel national ». Ils sont lus dans la variable d'environnement `GRIST_FORMULAIRES` (Render > Environment), jamais dans le dépôt public :

```
{"volumes": "https://…", "agricoles": "https://…", "economie": "https://…", "infrastructures": "https://…", "livrables": "https://…"}
```

Un formulaire absent de la variable n'est pas affiché. Seules les adresses commençant par `https://` sont retenues.

## Après une réponse

Les réponses arrivent dans la page correspondante (4. Volumes, 5. Économie agricole, etc.) avec le statut « à vérifier ». Pour les retrouver, filtrer la colonne *Statut validation*.

## Les autres formulaires du cahier des charges

Ils ne figurent pas parmi les cinq prioritaires. Les tables sont prêtes et les règles autorisent déjà les réponses :
- **Filières** : table `Filieres` ;
- **Paramétrage d'un levier** : table `Leviers_valeurs` ;
- **Proposition ou contestation** : table `Contestations`.

Ils se créent de la même manière.
