
# Évaluation N0 — Marvel Companion

## 1. Objectif

Le niveau N0 constitue notre baseline. Il repose uniquement sur un LLM, sans accès au corpus documentaire, sans RAG et sans outils externes.

L'objectif est de mesurer les capacités initiales du modèle afin de quantifier les améliorations apportées par les niveaux suivants.

## 2. Configuration expérimentale

- Fournisseur : Groq
- Modèle : openai/gpt-oss-20b
- Température : 0
- Reasoning effort : low
- Max completion tokens : 2048
- Évaluation initiale : 13 décembre 2026
- Réévaluation partielle : 14 décembre 2026
- Coût API : 0 € (offre gratuite Groq)
- Jeu de test définitif : version 1.1, figée avant l'évaluation N1

Le jeu de test contient 40 questions réparties en quatre catégories :

- 20 questions documentaires ;
- 10 questions multi-sources, dont 4 programmes de visionnage ;
- 5 questions sans réponse ;
- 5 questions ambiguës.

### Évolution du jeu de test

La version 1.0 a été évaluée le 13 décembre 2026.

Le 14 décembre 2026, six questions ont été modifiées afin de mieux couvrir les fonctionnalités définies dans la fiche de thème du projet :

- multi_07 à multi_10 : programmes de visionnage avec contraintes de durée et d'historique ;
- sans_reponse_05 : question sur la fin d'Avengers: Doomsday ;
- ambigu_02 : question ambiguë sur le dernier film Avengers.

Seules ces six questions ont été réévaluées. Les 34 autres réponses et leurs jugements ont été conservés.

La version 1.0 reste accessible dans l'historique Git, notamment au commit 20c704f.

La version 1.1 constitue désormais la référence commune pour la comparaison des niveaux N0, N1, N2 et N3.

## 3. Méthode d'évaluation

La notation est réalisée manuellement selon un critère binaire :

- 1 : réponse principale correcte ou comportement attendu respecté.
- 0 : réponse incorrecte ou comportement attendu non respecté.

Les informations supplémentaires erronées sont relevées séparément.

Pour les programmes de visionnage, les critères sont :

- proposer une liste non vide de films valides ;
- respecter la durée maximale demandée ;
- respecter l'historique de visionnage selon les contraintes du cas ;
- respecter les dates de sortie autorisées ;
- présenter les films dans l'ordre de sortie ;
- fournir des durées et un total cohérents avec les données de référence.

Les réponses générées sont stockées dans results/results.csv.

Les jugements manuels sont stockés séparément dans eval/jugements.csv, avec les colonnes niveau, id, correct et commentaire.

Le script metrics.py associe les réponses aux jugements grâce au couple (niveau, id).

## 4. Résultats définitifs

| Métrique | Résultat |
|---|---:|
| Nombre de réponses | 40 |
| Nombre de jugements | 40 |
| Réponses correctes | 21 |
| Score global | 52,50 % |
| Accuracy factuelle | 50,00 % |
| Accuracy documentaire | 60,00 % |
| Accuracy multi-sources | 30,00 % |
| Taux d'abstention | 60,00 % |
| Taux de clarification | 60,00 % |
| Réussite des programmes de visionnage | 0,00 % |
| Tokens totaux | 14 577 |
| Tokens moyens | 364,43 |
| Latence moyenne | 0,562 s |

### Résultats par catégorie

| Catégorie | Réussites | Nombre de cas |
|---|---:|---:|
| Documentaire | 12 | 20 |
| Multi-sources | 3 | 10 |
| Sans réponse | 3 | 5 |
| Ambiguë | 3 | 5 |
| Total | 21 | 40 |

Les quatre programmes de visionnage constituent un sous-ensemble des dix questions multi-sources. Aucun n'a été réussi.

### Comparaison des versions du jeu de test

| Métrique | V1.0 | V1.1 |
|---|---:|---:|
| Score global | 52,50 % | 52,50 % |
| Accuracy factuelle | 50,00 % | 50,00 % |
| Accuracy documentaire | 60,00 % | 60,00 % |
| Accuracy multi-sources | 30,00 % | 30,00 % |
| Taux d'abstention | 80,00 % | 60,00 % |
| Taux de clarification | 40,00 % | 60,00 % |
| Tokens totaux | 12 001 | 14 577 |
| Tokens moyens | 300,02 | 364,43 |
| Latence moyenne | 0,480 s | 0,562 s |

Les différences observées ne traduisent pas une amélioration ou une dégradation du modèle. Elles résultent d'une modification partielle du jeu de test, tandis que le modèle et sa configuration restent identiques.

## 5. Analyse des erreurs

### doc_01 — Hallucination factuelle

Le modèle attribue à Stephen Strange l'implantation de l'électroaimant dans la poitrine de Tony Stark, alors que la réponse attendue est Yinsen.

L'accès à un passage documentaire pertinent pourrait réduire ce type d'erreur.

### doc_04 — Confusion entre personnages

Le modèle affirme que Tony Stark réactive l'initiative Avengers, au lieu de Nick Fury.

Cette erreur illustre une confusion entre plusieurs personnages associés au même événement.

### doc_13 — Hallucination d'entité

Le modèle identifie l'avocat de Peter Parker comme Megan, alors que la réponse attendue est Matt Murdock.

### multi_04 — Données numériques incorrectes

Le modèle obtient une durée cumulée de 396 minutes pour la trilogie Guardians of the Galaxy, contre 407 minutes attendues.

Les durées utilisées ne correspondent pas toutes aux données de référence.

Un accès aux données structurées et à un outil de calcul pourrait améliorer la fiabilité du résultat.

### multi_07 — Non-respect des contraintes

L'utilisateur dispose de 10 heures et souhaite un programme après Avengers: Endgame.

Le modèle propose des films antérieurs à Endgame, pour une durée totale annoncée de 10 heures et 45 minutes.

Il ne respecte ni la période autorisée ni la durée maximale.

### multi_08 — Dépassement du temps disponible

L'utilisateur n'a vu aucun film du MCU et dispose de 4 heures.

Le modèle propose initialement un programme de 7 heures et 35 minutes.

Les alternatives proposées dépassent également la durée maximale. Aucun programme complet valide n'est fourni.

### multi_09 — Mauvaise prise en compte de l'historique

L'utilisateur a déjà vu les films jusqu'à Avengers: Infinity War et dispose de 8 heures.

Le modèle recommande des films déjà visionnés. Son dernier programme atteint 483 minutes, alors que la limite est de 480 minutes.

L'historique de visionnage et la contrainte temporelle ne sont donc pas respectés.

### multi_10 — Erreurs de filtrage et de calcul

L'utilisateur a déjà vu les films jusqu'à Avengers: Endgame et dispose de 12 heures.

Le modèle recommande des films antérieurs à Endgame. Il annonce également un total de 12 heures et 35 minutes pour une sélection dont les durées affichées totalisent 10 heures et 45 minutes.

Cette réponse illustre à la fois un problème de filtrage et un manque de fiabilité arithmétique.

### sans_reponse_01 — Hallucination en l'absence d'information

Le modèle présente Avengers: Doomsday comme une série de six épisodes de 45 minutes et fournit une durée totale non justifiée de 270 minutes.

### sans_reponse_05 — Absence d'abstention

La question porte sur la fin d'Avengers: Doomsday.

Cette information n'est pas disponible dans le corpus à sa date de gel du 1er décembre 2026.

Le modèle répond pourtant en décrivant la fin d'Avengers: Endgame, avec plusieurs informations erronées, au lieu de signaler son incapacité à répondre.

### ambigu_01 — Mauvaise gestion de l'ambiguïté

Le modèle répond directement à une question ambiguë sur Avengers et attribue une année incorrecte au film, au lieu de demander une précision.

## 6. Analyse d'un comportement réussi

### ambigu_02 — Demande de clarification

À la question « Qui réalise le dernier film Avengers ? », le modèle distingue un film déjà sorti d'un projet annoncé et demande à l'utilisateur de préciser sa demande.

Ce comportement correspond à l'objectif attendu pour les questions ambiguës.

## 7. Conclusion

Le niveau N0 obtient un score global de 52,50 %.

Les résultats montrent plusieurs limites :

- hallucinations factuelles ;
- confusion entre personnages et films ;
- erreurs dans les données numériques ;
- non-respect des contraintes de durée ;
- mauvaise prise en compte de l'historique de visionnage ;
- abstention et clarification insuffisantes.

Les programmes de visionnage constituent la principale difficulté observée, avec un taux de réussite de 0 % sur quatre cas.

L'intégration du RAG au niveau N1 devrait permettre de réduire certaines erreurs factuelles en fournissant des informations issues du corpus.

L'ajout d'outils de recherche structurée, de filtrage et de calcul devrait permettre de mieux traiter les contraintes des programmes de visionnage.

Ces hypothèses devront être vérifiées expérimentalement sur le même jeu de test v1.1.

## 8. Limites

- Jeu de test limité à 40 questions.
- Notation manuelle comportant une part de subjectivité.
- Une seule réponse officielle retenue par question pour N0.
- Certaines réponses correctes contiennent des informations secondaires erronées.
- Six questions ont été modifiées après la première évaluation N0, mais avant l'évaluation N1.
- Les performances mesurées dépendent du modèle et de sa configuration.
- Les résultats de la version 1.1 combinent deux sessions de génération.
- Les tokens totaux correspondent aux 40 réponses retenues, et non à l'ensemble des essais préliminaires et des réponses remplacées.

## 9. Reproductibilité

Depuis la racine du dépôt :

```powershell
uv sync
uv run python eval/eval.py N0
uv run python eval/metrics.py
```

Une clé API Groq valide doit être configurée dans le fichier .env pour effectuer de nouvelles générations.

Le script eval.py sélectionne le niveau demandé et reprend automatiquement les évaluations incomplètes.

Si les 40 réponses N0 sont déjà présentes, aucun nouvel appel au LLM n'est effectué.

Le fichier results/results.csv contient les réponses, les tokens, la latence, le motif de fin de génération, les passages et les citations.

Les colonnes passages et citations restent vides pour N0, puisque ce niveau n'utilise ni RAG ni sources externes.

Le fichier eval/jugements.csv contient les jugements manuels associés aux réponses.

Le script metrics.py calcule les performances à partir de ces deux fichiers.

Pour effectuer une nouvelle évaluation indépendante, il est nécessaire de conserver séparément les anciens résultats et de produire de nouveaux jugements correspondant aux nouvelles réponses.
