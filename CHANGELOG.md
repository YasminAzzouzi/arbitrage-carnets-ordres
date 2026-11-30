# Journal des modifications

## Non publié

### Ajouts

- Mode `--metals` pour suivre les carnets d’ordres de l’or et de l’argent tokenisés.
- Connecteur public BitMart pour les carnets PAXG, XAUT, KAU et KAG.
- Tableau des prix et de la profondeur des carnets de métaux, avec ratios indicatifs argent/or par once troy.

### Documentation

- Schéma d’architecture, déroulement d’un cycle de collecte et tableau des paramètres dans le README.

## 1.3.0 — 16 novembre 2026

- Ajout des carnets USDT d’OKX, KuCoin et Gate.io et des carnets JPY de bitFlyer, bitbank et Coincheck.
- Calcul du taux de change implicite, avec lissage médian, seuil de fraîcheur et décote de conversion.
- Détection des circuits entre devises et suivi des soldes du portefeuille dans leurs devises d’origine.
- Affichage du taux de change dans le tableau de bord, la base SQLite et les exports CSV.

## 1.2.0 — 15 novembre 2026

- Ajout des modes de simulation, de test et de production sur Binance et Bybit.
- Suivi des positions, des coûts d’acquisition et des gains réalisés ou latents.
- Contrôles de l’exposition, de la taille des ordres, de l’écart minimal et de la perte quotidienne.
- Journal des opérations, statistiques par session et exports CSV.

## 1.1.0 — 15 novembre 2026

- Ajout des contrôles Ruff, mypy et pytest dans l’intégration continue.
- Extension des tests des connecteurs, du moteur, de SQLite et des modèles.
- Correction du formatage des montants exprimés en millions.

## 1.0.0 — 14 novembre 2026

- Collecte des carnets Binance, Kraken et Bybit.
- Calcul du VWAP, du glissement et des écarts nets interplateformes et triangulaires.
- Filtrage des pics et des instantanés trop anciens.
- Stockage SQLite asynchrone, export CSV et tableau de bord dans le terminal.
