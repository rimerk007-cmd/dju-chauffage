# dju-chauffage

Calculez les **degrés-jours unifiés (DJU) de chauffage** pour n'importe quelle ville, à partir des températures historiques d'[Open-Meteo](https://open-meteo.com/) (gratuit, sans clé d'API). Un seul fichier Python, bibliothèque standard uniquement.

Les DJU permettent de **comparer deux hivers** et de savoir si une hausse de consommation vient du froid… ou d'un problème sur l'installation de chauffage.

## Utilisation

```bash
# DJU de l'hiver 2025-2026 à Paris
python dju.py --ville paris --debut 2025-10-01 --fin 2026-04-30

# Détail mois par mois, coordonnées libres
python dju.py --lat 48.8566 --lon 2.3522 --debut 2025-01-01 --fin 2025-12-31 --mensuel

# Comparer avec l'hiver précédent et estimer la consommation attendue
python dju.py --ville paris --debut 2025-10-01 --fin 2026-04-30 \
              --ref-debut 2024-10-01 --ref-fin 2025-04-30 --ref-conso 9800
```

Exemple de sortie pour une comparaison :

```
Lieu : paris   Base : 18 °C
Période : 2025-12-01 → 2025-12-31 (31 jours)
DJU : 403

Référence : 2024-12-01 → 2024-12-31, DJU 341
Écart de rigueur climatique : +18.2 %
Consommation attendue à usage identique : 1 773 kWh
```

Villes prédéfinies : Paris, Boulogne-Billancourt, Versailles, Saint-Denis, Créteil, Lyon, Marseille, Lille, Strasbourg, Bordeaux. Pour les autres, utilisez `--lat` et `--lon`.

## C'est quoi, un DJU ?

Pour chaque jour, on compare la température moyenne extérieure à une température de référence de **18 °C** :

```
DJU du jour = max(0 ; 18 − (Tmin + Tmax) / 2)
```

Une journée à 5 °C de moyenne compte 13 DJU ; une journée à 20 °C n'en compte aucun. On additionne ensuite les jours de la période. Plus le total est élevé, plus il a fallu chauffer.

Le script utilise cette méthode « moyenne », la plus courante. D'autres méthodes (dont celle du COSTIC, utilisée par les professionnels du chauffage) tiennent compte de l'amplitude de la journée et donnent des valeurs légèrement différentes. La base est modifiable avec `--base`.

## Interpréter le résultat

La consommation de chauffage est à peu près proportionnelle aux DJU. Si l'hiver a été **10 % plus froid** (DJU +10 %), une consommation **10 % plus élevée** est normale.

En revanche, si votre consommation augmente nettement plus que les DJU, à usage identique (même température de consigne, même occupation), quelque chose a changé : réglages, isolation, ou rendement de la chaudière qui se dégrade.

## Et si c'est la chaudière ?

Une chaudière encrassée ou mal réglée consomme plus pour le même confort. L'entretien annuel, obligatoire pour les chaudières de 4 à 400 kW, comprend justement le nettoyage et le contrôle des réglages, et donne lieu à une attestation remise sous 15 jours, à conserver au moins deux ans.

Si vous êtes en région parisienne et que votre consommation dérive sans explication climatique, un chauffagiste peut vérifier l'installation : voir par exemple ce service d'**[entretien de chaudière à Paris et en Île-de-France](https://lesbonschauffagiste.fr/entretien-chaudiere.html)**.

## Limites

- Les températures proviennent des archives de modèles météo d'Open-Meteo, pas d'une station précise : de petits écarts avec les DJU officiels de Météo-France sont normaux.
- La relation consommation/DJU suppose un usage stable. L'eau chaude sanitaire, qui ne dépend pas du froid, fausse un peu le calcul si elle est produite par la même chaudière.

## Licence

[MIT](LICENSE)
