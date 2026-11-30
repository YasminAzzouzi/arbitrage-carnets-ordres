# Arbitrage de cryptoactifs par carnets d’ordres

Surveillance des écarts de prix entre plateformes, analyse de la profondeur des carnets d’ordres et exécution facultative. Le programme interroge les API REST publiques, calcule les prix moyens d’exécution pondérés par le volume (VWAP) et évalue les circuits interplateformes et triangulaires en tenant compte du glissement, des frais de preneur et de la fraîcheur des données. Les carnets cotés en JPY sont comparés aux carnets en USDT au moyen d’un taux de change implicite calculé à partir des marchés.

## Plateformes prises en charge

| Plateforme | Devise de cotation | Exemples | Frais indicatifs apporteur / preneur (pb) | Exécution signée |
|---|---|---|---|---|
| Binance | USDT | BTC/USDT, ETH/USDT, ETH/BTC | 10 / 10 | Test et production |
| Kraken | USDT, USD, EUR | BTC/USDT, ETH/USDT | 16 / 26 | — |
| Bybit | USDT | BTC/USDT, ETH/USDT, ETH/BTC | 10 / 10 | Test et production |
| OKX | USDT | BTC/USDT, ETH/USDT | 8 / 10 | — |
| KuCoin | USDT | BTC/USDT, ETH/USDT | 10 / 10 | — |
| Gate.io | USDT | BTC/USDT, ETH/USDT | 16 / 20 | — |
| bitFlyer | JPY | BTC/JPY, ETH/JPY | 12 / 12 | — |
| bitbank | JPY | BTC/JPY, ETH/JPY | 12 / 12 | — |
| Coincheck | JPY | BTC/JPY, ETH/JPY | 15 / 25 | — |

Les frais par défaut sont des estimations. Vérifiez le barème de votre compte, votre volume et vos éventuelles remises.

## Démarrage

Python 3.11 ou version ultérieure.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Le mode `monitor`, activé par défaut, utilise exclusivement des données publiques en lecture seule. Exemple avec suivi pendant vingt secondes et export CSV à la fermeture :

```sh
python main.py --pairs BTC/USDT,ETH/USDT --volume 1000 --duration 20 --export /tmp/session.csv
```

Ajoutez `BTC/JPY` ou `ETH/JPY` à `--pairs` pour inclure les carnets japonais.

| Option | Valeur par défaut | Rôle |
|---|---|---|
| `--pairs` | `BTC/USDT,ETH/USDT` | Paires séparées par des virgules |
| `--volume` | `default_volume_quote` | Montant utilisé pour parcourir le carnet |
| `--min-spread` | `min_spread_bps` | Écart net minimal en points de base |
| `--export` | Désactivé | Chemin du CSV de la session |
| `--interval` | `poll_interval` | Intervalle entre deux collectes, en secondes |
| `--duration` | `0` | Durée en secondes. Avec `0`, arrêt par Ctrl+C |
| `--config` | `config.yaml` | Chemin du fichier de configuration |
| `--exchanges` | Plateformes activées | Sous-ensemble, par exemple `binance,bybit` |
| `--metals` | Désactivé | Ajoute les carnets de métaux et les ratios argent/or |
| `--mode` | `monitor` | Sélection du mode d’exécution |
| `--ack-live-risk` | Désactivé | Confirmation requise en production |

Les options de la ligne de commande priment sur [config.yaml](config.yaml), qui prime sur les valeurs intégrées.

## Or et argent tokenisés

L’option `--metals` ajoute les carnets de métaux aux paires habituelles.
Elle affiche le meilleur prix d’achat et de vente, la profondeur de chaque
côté du carnet et les écarts interplateformes pour un même jeton.

```sh
python main.py --metals --mode monitor --duration 30
```

| Plateforme | Carnets interrogés |
|---|---|
| Binance | PAXG/USDT |
| Gate.io | PAXG/USDT, XAUT/USDT |
| Bybit | XAUT/USDT |
| Kraken | PAXG/USD, XAUT/USD, XAUT/USDT |
| BitMart | PAXG/USDT, XAUT/USDT, KAU/USDT, KAG/USDT |

Les cotations dépendent de l’accessibilité des API et des carnets retournés.
Le carnet BTC/USD de Kraken sert au calcul du taux USD/USDT implicite
lorsqu’un carnet BTC/USDT est aussi disponible. Les frais BitMart sont
indicatifs. Une paire présente sur une seule plateforme apparaît dans le
tableau des carnets sans produire de route interplateformes.

Les ratios argent/or sont indicatifs et utilisent les milieux des carnets
dans la même devise. La comparaison s’effectue par once troy. Un KAU
représente un gramme, soit environ 31,1035 KAU par once. Chaque jeton reste
distinct dans les calculs d’arbitrage. Les paires de métaux de ce mode servent
à la surveillance et sont exclues de l’exécution d’ordres.

Le suivi d’EXAG exige un accès au carnet Temple. L’API de profondeur de Temple
demande une clé. Cette option ne se connecte pas à cette API, à des places
privées ou à un indice spot mondial. Le ratio argent/or calculé à partir de
deux carnets ne représente pas une paire directement négociable.

## Architecture

```text
                      +---------------------------------------+
                      | main.py                               |
                      | CLI, config.yaml et boucle asyncio    |
                      +-------------------+-------------------+
                                          |
                                 Collecte parallèle
                                          v
                      +---------------------------------------+
                      | connectors/                           |
                      | Binance, Bybit, Gate.io, Kraken,      |
                      | BitMart et autres API REST publiques  |
                      +-------------------+-------------------+
                                          |
                                          v
                      +---------------------------------------+
                      | core/models.py                        |
                      | Instantanés validés, carnets triés    |
                      +-------------------+-------------------+
                                          |
                      +-------------------+-------------------+
                      v                                       v
 +-----------------------------------------+    +------------------------------+
 | engine/fx.py, detector.py et             |    | engine/metals.py             |
 | vwap_calculator.py                      |    | Ratio argent/or par once     |
 | Conversion, VWAP, écarts et fraîcheur    |    | dans une devise commune      |
 +-------------------+---------------------+    +-------------+----------------+
                     |                                        |
     +---------------+---------------------+                  |
     v               v                     v                  v
 +-----------+  +--------------+       +---------------------------------------+
 | storage/  |  | execution/   |       | cli/dashboard.py et trading_panel.py  |
 | SQLite,   |  | Risque et    |       | Carnets, écarts et ratios             |
 | CSV       |  | modes actifs |       | Positions en mode trading            |
 +-----------+  +--------------+       +---------------------------------------+
```

| Module | Responsabilité |
|---|---|
| `main.py` | Configuration, boucle de collecte et arrêt propre |
| `connectors/` | API REST, formatage des symboles, limitation des requêtes et nouvelles tentatives |
| `connectors/bitmart.py` | Carnets publics des jetons de métaux sur BitMart |
| `core/models.py` | Validation et normalisation des instantanés |
| `engine/` | VWAP, glissement, recherche de circuits et taux de change implicite |
| `engine/metals.py` | Liste des marchés de métaux et ratios par once troy |
| `execution/` | Contrôles de risque, simulation, signatures et exécution d’ordres |
| `storage/` | Écritures SQLite, statistiques et exports CSV par session |
| `cli/` | Tableau des écarts, état des plateformes, positions et résultats |

Une boucle `asyncio` et une session HTTP partagée servent les connecteurs et les requêtes signées. À chaque passage, la collecte se fait en parallèle pour chaque couple plateforme et paire. Les demandes sont soumises à une limite par plateforme et les échecs admissibles entraînent de nouvelles tentatives à délai exponentiel aléatoire. Un carnet indisponible est ignoré pour le passage en cours.

Le moteur élimine les instantanés trop anciens, puis calcule les écarts. Les opportunités et rapports d’exécution sont mis en file d’attente et écrits par lots dans SQLite en mode WAL. Le tableau de bord s’actualise à chaque passage.

### Déroulement d’un cycle

1. `main.py` partage une session HTTP entre les connecteurs. Chaque requête
   respecte la limite de débit de sa plateforme. Les erreurs de transport
   déclenchent des tentatives espacées par un délai exponentiel aléatoire.
2. Les connecteurs convertissent les réponses en instantanés triés. Le moteur
   écarte les carnets trop anciens d’après leur heure de réception, actualise
   le taux implicite et teste les circuits disponibles.
3. Dans les modes de trading, les routes interplateformes admissibles passent
   par le contrôle de risque. Les routes de métaux ajoutées par `--metals`
   servent à la surveillance.
4. Les opportunités et les rapports d’exécution alimentent les files SQLite.
   Le tableau de bord affiche les résultats du cycle. À l’arrêt, le programme
   ferme la session HTTP et peut exporter les résultats au format CSV.

### Paramètres de configuration

| Clé | Valeur fournie | Effet |
|---|---|---|
| `poll_interval` | `2.0` | Intervalle cible entre les collectes, en secondes |
| `depth_levels` | `50` | Profondeur demandée par côté, selon les limites de l’API |
| `max_snapshot_age_ms` | `5000` | Âge maximal après réception |
| `spike_filter` | `20` relevés, `25` pb, `2` confirmations | Filtre des écarts atypiques |
| `fx` | BTC, fenêtre de `5`, bande de `200` pb, décote de `25` pb | Conversion des devises de cotation |
| `db_path` | `data/session.db` | Base SQLite des opportunités et des opérations |

Les limites par plateforme et les réglages d’exécution figurent dans
[config.yaml](config.yaml).

## Calcul des écarts

Le moteur utilise `Decimal`. Le calcul du VWAP parcourt les niveaux disponibles en proportionnant le dernier niveau au montant restant. Le glissement mesure la différence entre le VWAP obtenu et le meilleur prix du carnet, en points de base.

- **Circuit interplateformes.** Achat sur les offres de vente d’une plateforme et revente de la quantité obtenue sur les offres d’achat d’une autre. L’écart net tient compte du glissement et des frais de preneur des deux opérations.
- **Circuit triangulaire.** Boucle sur une seule plateforme à travers trois paires, par exemple BTC/USDT → ETH/BTC → ETH/USDT. Les frais s’appliquent à chaque opération. Ces circuits sont affichés à titre d’analyse.
- **Filtre des pics.** Compare chaque écart net à la médiane glissante de son circuit. Une valeur atypique doit être confirmée sur plusieurs passages consécutifs.
- **Taux de change implicite.** Le rapport des prix médians d’un actif de référence, BTC par défaut, convertit les devises de cotation. Le taux est lissé par médiane glissante. Les circuits entre devises sont suspendus lorsque le taux est trop ancien ou atypique. Une décote configurable représente le coût de conversion.

Les groupes `triangular_triplets`, `spike_filter` et `fx` de [config.yaml](config.yaml) permettent de régler ces calculs. Les circuits avec conversion reportent `fx_rate` et `fx_quote` dans le tableau de bord et les exports.

### Formules

Pour un montant cible `Q`, chaque niveau consommé contribue au montant
`p_i × a_i`. Le dernier niveau peut être consommé partiellement.

```text
VWAP = somme(p_i × a_i) / somme(a_i)
ratio de remplissage = montant exécuté / Q
montant restant = Q − montant exécuté
glissement (pb) = (VWAP − prix de référence) / prix de référence × 10 000
```

Pour un achat sur A suivi d’une vente sur B, posons `a` le meilleur prix
vendeur sur A et `b` le meilleur prix acheteur sur B.

```text
écart brut (pb) = (b − a) / a × 10 000
glissement cumulé (pb) = ((VWAP achat − a) / a + (b − VWAP vente) / b) × 10 000
écart net (pb) = écart brut − glissement cumulé − frais A − frais B
résultat net = recette × (1 − taux de frais B) − coût × (1 + taux de frais A)
```

Pour un circuit triangulaire, le rapport théorique au premier niveau est le
meilleur prix acheteur de la troisième paire divisé par le produit des
meilleurs prix vendeurs des deux premières. Le glissement est la différence
entre ce rapport et le rapport obtenu en parcourant les trois carnets. Les
frais de preneur s’appliquent aux trois étapes.

Le taux implicite JPY par USDT est le rapport entre le prix médian BTC/JPY et
le prix médian BTC/USDT. Le lissage utilise cinq observations par défaut, avec
une bande de validation de 200 points de base et une décote de 25 points de
base. La décote s’applique une seule fois à l’opération en devise étrangère.

## Modes d’exécution

| Mode | Comportement |
|---|---|
| `monitor` | Suivi des écarts en lecture seule |
| `paper` | Simulation sur les niveaux observés, avec suivi des soldes et des gains ou pertes |
| `testnet` | Ordres LIMIT IOC signés sur les réseaux de test de Binance et Bybit |
| `live` | Ordres réels sur Binance et Bybit avec fonds réels |

Le mode `live` exige des identifiants et l’option `--ack-live-risk`. Les identifiants sont lus dans les variables d’environnement `BINANCE_API_KEY`, `BINANCE_API_SECRET`, `BYBIT_API_KEY` et `BYBIT_API_SECRET`. En mode test, les plateformes sans identifiants passent en surveillance. Les carnets Kraken contribuent à la surveillance et à la simulation.

La rubrique `trading` contrôle les plafonds par opération et d’exposition, la limite de perte quotidienne, l’écart minimal et le type d’ordre. Les ordres sont de type LIMIT IOC par défaut, avec une marge de prix `price_buffer_bps`. Le réglage `market_orders: true` autorise les ordres au marché.

Les soldes simulés sont exprimés dans la devise de chaque plateforme. Les opérations entre devises sont comptabilisées dans leurs devises respectives, puis la valeur totale du portefeuille est exprimée en USDT au taux implicite. Les opérations sont enregistrées dans la table `trades` avec un `session_id`. Avec `--export`, le fichier `trades_<nom>.csv` accompagne le CSV des opportunités.

## Tests et intégration continue

```sh
pip install -r requirements-dev.txt
ruff check .
ruff format --check .
mypy core connectors engine storage cli execution main.py tests
python -m pytest --cov --cov-report=term
```

Les tests utilisent des carnets simulés, des réponses HTTP préparées et une base SQLite temporaire. Ils s’exécutent sans accès réseau. La couverture minimale est de 85 %. L’[intégration continue](.github/workflows/ci.yml) vérifie Python 3.11, 3.12 et 3.13.

## Docker

```sh
docker build -t cex-orderbook-arbitrage .
docker run --rm cex-orderbook-arbitrage
```

Le conteneur utilise un compte non privilégié. Montez un volume sur `/app/data` pour conserver la base SQLite.

## Limites

- La collecte REST observe des instantanés. Les opportunités entre deux collectes échappent à la détection.
- Certaines plateformes omettent l’horodatage ou utilisent une horloge décalée. L’affichage de la latence dépend de ces informations.
- Les estimations n’intègrent pas les délais de transfert, les contraintes de retrait, le risque de contrepartie ni les variations propres au barème de chaque compte.
- Ce logiciel ne constitue pas un conseil financier. Les données peuvent être retardées, inexactes ou indisponibles.

## Licence

MIT. Voir le texte de la [licence](LICENSE).
