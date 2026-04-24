# 📊 BACKTEST TOTAL — Rapport détaillé

**Généré le** : 2026-03-31 17:19
**Matchs testés** : 2393
**Mise** : 20.0 € | **Edge min** : 5.0%
**Filtre cotes** : [1.2 ; 8.0]
**Filtres stratégie** : 1X2 edge>=6.5% ; goals edge>=5.0% ; entropy1X2<=1.08
**League gating** : 0 ligue(s) bloquée(s) (seuil ROI train <= -1.0% avec >= 80 paris)
**Fallback gating** : 0 ligue(s) bloquée(s) (top 2 ligues faibles, ROI <= 2.0%, >= 20 paris, force_worst=1)
**Hard gating** : 0 ligue(s) bloquée(s) (ids='')
**Calibration 1X2** : active (ovr_binning_v2_segmented_by_league)

---

## 1. Classement par marché (ROI)

| Marché | Paris | Win Rate | P&L | ROI |
|--------|-------|----------|-----|-----|
| 🔴 Over 2.5 buts | 0 | 0.0% | +0 € | +0.00% |
| 🔴 Under 2.5 buts | 0 | 0.0% | +0 € | +0.00% |
| 🔴 BTTS (Both Teams To Score) | 0 | 0.0% | +0 € | +0.00% |
| 🔴 1X2 (Domicile/Nul/Extérieur) | 346 | 28.0% | -244 € | -3.53% |

---

## 2. Performance par ligue

| Ligue | Paris | Win Rate | P&L | ROI |
|-------|-------|----------|-----|-----|
| 🟢 France — Ligue 1 | 75 | 29.3% | +147 € | +9.81% |
| 🟢 England — Premier League | 95 | 33.7% | +137 € | +7.22% |
| 🔴 Spain — La Liga | 99 | 27.3% | -198 € | -10.00% |
| 🔴 Germany — Bundesliga | 77 | 20.8% | -330 € | -21.45% |

---

## 3. Sweep hard-gating (ROI 1X2)

| Combo ligues bloquées | Nb ligues bloquées | Paris 1X2 | WR 1X2 | P&L 1X2 | ROI 1X2 |
|------------------------|-------------------|-----------|--------|----------|----------|
| (none) | 0 | 346 | 28.0% | -244 € | -3.53% |
