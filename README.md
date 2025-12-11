# Orders Revenue Analyzer
A minimal script to compute revenue stats from orders JSONL and detect suspicious orders.

## Usage

### Prerequisites
- Python 3.x
- Standard library only (no `pip install` needed)

### Running the Analyzer
Use the `solution.py` script to analyze an orders file.
```bash
~ python solution.py -h
usage: solution.py [-h] [-from= FROM_DATE] file

Compute revenue stats from orders JSONL.

positional arguments:
  file              Path to orders.json

options:
  -h, --help        show this help message and exit
  -from= FROM_DATE  Filter orders from this date (YYYY-MM-DD)
```
```bash
# Basic usage
python solution.py orders.json

# Filter orders by date (inclusive)
python solution.py orders.json -from= 2024-11-01
```

### Running Tests
Run the unit tests to verify the logic.

```bash
python -m unittest test_orders.py
# or directly
python test_orders.py
```


## Mindset Questions

### 1. Si ce programme tournait en production, **que surveiller / logger** en priorité ?

- **Taux d’erreurs de parsing JSON** : Un pic soudain d'erreurs indique souvent un export corrompu en amont.
- **Volume de commandes suspectes** : Alerter si le pourcentage de commandes avec `amount < 0` ou `marketplace` vide dépasse un seuil critique (signe de régression ou fraude).
- **Intégrité des données financières** : Logger les totaux calculés pour réconciliation avec le système source.
- **Performance** : Temps de traitement par fichier et consommation mémoire.

### 2. Si le fichier passait de **10 Ko → 10 Go**, que changerais-tu dans ton approche ?

- **Streaming (Lecture ligne par ligne)** : Remplacer `f.readlines()` (qui charge tout en RAM) par une itération paresseuse sur le fichier objet (`for line in f:`).
- **Traitement à la volée** : Ne pas stocker la liste `orders = []`. Passer un générateur à la fonction d'analyse ou mettre à jour les statistiques au fur et à mesure de la lecture.
- **Optimisation I/O** : Utiliser un buffer de lecture plus grand si nécessaire, ou paralléliser le parsing (multiprocessing) si le CPU devient le goulot d'étranglement.

### 3. Quel est selon toi le **cas de test prioritaire**, et pourquoi ?

**Le "Faux Positif" ou l'Anomalie Discrète** :
- Détection correcte des commandes suspectes: car impact direct sur les décisions et la fiabilité des stats

- Un cas où le JSON est valide syntaxiquement mais invalide métier, sans provoquer de crash (ex: `{"amount_cents": 100.0}` ou `{"amount_cents": -0}`).
   - **Pourquoi ?**
      - Un crash est visible et bloque le traitement (donc on le fixe vite).
      - Une commande ignorée silencieusement ou mal calculée fausse les statistiques financières. C'est le plus dangereux pour la fiabilité du rapport final ("anomalies discrètes sans impact immédiat" mais impactant la vérité comptable).
