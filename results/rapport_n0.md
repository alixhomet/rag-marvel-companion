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
- Date d'évaluation : 13 décembre 2026
- Coût API : 0 €
- Jeu de test : version 1.0, figée avant évaluation

Le jeu de test contient 40 questions réparties en quatre catégories : 20 documentaires, 10 multi-sources, 5 sans réponse et 5 ambiguës.

## 3. Méthode d'évaluation

La notation est réalisée manuellement selon un critère binaire :

- 1 : réponse principale correcte ou comportement attendu respecté.
- 0 : réponse incorrecte ou comportement attendu non respecté.

Les informations supplémentaires erronées sont relevées séparément.

## 4. Résultats

| Métrique | Résultat |
|---|---:|
| Score global | 52,50 % |
| Accuracy factuelle | 50,00 % |
| Accuracy documentaire | 60,00 % |
| Accuracy multi-sources | 30,00 % |
| Taux d'abstention | 80,00 % |
| Taux de clarification | 40,00 % |
| Tokens totaux | 12 001 |
| Tokens moyens | 300,02 |
| Latence moyenne | 0,480 s |

## 5. Analyse des erreurs

### doc_01 — Hallucination factuelle

Le modèle attribue à Stephen Strange l'implantation de l'électroaimant dans la poitrine de Tony Stark, alors que la réponse attendue est Yinsen.

### doc_04 — Confusion entre personnages

Le modèle affirme que Tony Stark réactive l'initiative Avengers, au lieu de Nick Fury.

### doc_13 — Hallucination d'entité

Le modèle identifie l'avocat de Peter Parker comme Megan, alors que la réponse attendue est Matt Murdock.

### multi_04 — Données numériques incorrectes

Le modèle obtient une durée cumulée de 396 minutes pour la trilogie Guardians of the Galaxy, contre 407 minutes attendues. Les durées utilisées ne correspondent pas toutes aux données de référence.

### multi_07 — Omission d'information

Le modèle oublie le premier film Ant-Man dans son calcul. Il obtient 258 minutes au lieu de 359 minutes.

### sans_reponse_01 — Hallucination en l'absence d'information

Le modèle présente Avengers: Doomsday comme une série de six épisodes de 45 minutes et fournit une durée totale non justifiée de 270 minutes.

### ambigu_01 — Mauvaise gestion de l'ambiguïté

Le modèle répond directement à une question ambiguë sur Avengers et attribue une année incorrecte au film, au lieu de demander une précision.

## 6. Conclusion

Le niveau N0 présente des performances limitées en matière de fiabilité factuelle, particulièrement pour les questions multi-sources.

Malgré une consigne explicite interdisant d'inventer des informations, le modèle produit plusieurs hallucinations. Il présente également des difficultés à identifier les ambiguïtés.

L'intégration du RAG devrait permettre de réduire les erreurs factuelles en fournissant des informations issues du corpus. L'ajout d'outils de recherche structurée et de calcul pourrait améliorer les performances sur les questions multi-sources.

Ces améliorations devront être vérifiées expérimentalement sur le même jeu de test.

## 7. Limites

- Jeu de test limité à 40 questions.
- Notation manuelle comportant une part de subjectivité.
- Une seule exécution officielle par question pour N0.
- Certaines réponses correctes contiennent des informations secondaires erronées.
- Les performances mesurées dépendent du modèle et de sa configuration.

## 8. Reproductibilité

Depuis la racine du dépôt :

```powershell
uv run python eval/eval.py
uv run python eval/score_n0.py
uv run python eval/metrics.py
```

Les réponses et leurs métriques sont conservées dans `results/results.csv`. Le script de notation correspond aux réponses de cette exécution officielle et doit être adapté si une nouvelle génération est effectuée.