# Rapport Backtest : Steamers + tri Bruit / Mal ajusté

## Inventaire (tous les matchs mappés)

- **Fixtures mappés** : 87
- **Sans signal ≥ 5%** : 42
- **MAL_AJUSTEE** (réajustement plausible) : 12
- **TENTATIVE** : 7
- **NOISE** (bruit / cotation instable) : 26

Export détail : `steamer_signals_tiered.json`

## Backtest — **paris uniquement si analyse intelligente** (`MAL_AJUSTEE`)

- **Règle** : on ne compte comme pari que les matchs classés **MAL_AJUSTEE** (réajustement structurel, pas bruit bookmaker).
- **Seuil signal 1X2** : > 5 % de baisse sur une jambe
- **Paris placés (intelligents)** : 1
- **Ignorés** (même signal ≥ seuil mais TENTATIVE / NOISE) : 1
- **Win rate** : 100.0 %
- **ROI** : **+205.00 %**
- **Profit net** (100 € / pari) : +205.00 €

### Détail par classe (uniquement paris réellement pris)

| Classe | Paris | Gagnés | Profit | ROI |
|--------|------:|-------:|-------:|----:|
| MAL_AJUSTEE | 1 | 1 | +205.00 € | +205.00 % |
| TENTATIVE | 0 | 0 | +0.00 € | +0.00 % |
| NOISE | 0 | 0 | +0.00 € | +0.00 % |

### Contrefactuel : signaux ignorés (non intelligents)

| Date | Match | Classe | Côté | Chute | Aurait été | P/L théorique |
|---|---|---|---|---|:---:|---:|
| 2026-03-18 | Bayern Munich vs Atalanta BC | TENTATIVE | Draw | 8.1% | LOSS | -100.0 € |

## Historique des paris pris (MAL_AJUSTEE)

| Date | Match | Classe | Côté | Ouverture | Clôture | Chute | Résultat | Profit |
|---|---|---|---|---:|---:|---|---|---:|---:|
| 2026-03-19 | Lyon vs Celta Vigo | MAL_AJUSTEE | Away | 3.75 | 3.05 | 23.0% | WIN | +205.0 € |
