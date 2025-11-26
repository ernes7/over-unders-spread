# Model Calibration - Future Considerations

## Overview
Use book lines as empirical ground truth to learn a mapping from model predictions.

---

## 1. Linear Calibration

Fit separate coefficients for totals and spreads:

```
book_total = a_total + b_total * model_total
book_spread = a_spread + b_spread * model_spread
```

### Storage: `calibration/coefficients.json`
```json
{
  "totals": {"a": 3.2, "b": 0.97, "n": 84},
  "spreads": {"a": -0.4, "b": 1.05, "n": 84}
}
```

### Apply:
```python
total = a_total + b_total * raw_total
spread = a_spread + b_spread * raw_spread
```

### Spread-specific note:
- If `abs(b_spread - 1.0) < 0.05`, lock `b_spread = 1.0` and only use intercept
- Keeps spread↔win-probability mapping sane

---

## 2. History Storage

### Row format:
```json
{
  "date": "2025-11-25",
  "home": "Lakers",
  "away": "Clippers",
  "model_total": 229.5,
  "book_total": 228.5,
  "model_spread": -6.2,
  "book_spread": -6.5
}
```

### Rules:
- Only record rows where book lines exist
- Enforce single convention for spreads (negative = home favored)
- Assert convention when recording to avoid silent sign flip bugs

```python
def record(self, game: Game, prediction: Prediction) -> None:
    if game.book_total is None or game.book_spread is None:
        return
    # append row to history.json
```

---

## 3. CLI Flow

### `--calibrate` command:
1. Load `history.json`
2. If `len(history) < MIN_N` (20): print "not enough data" and bail
3. Fit totals + spreads regressions
4. Write `coefficients.json`
5. Print summary:
   ```
   totals: a=+3.1, b=0.97, RMSE=4.2, n=52
   spreads: a=-0.3, b=1.02, RMSE=1.8, n=52
   ```

### Normal run:
- If calibration file exists → apply
- Else → use raw model

---

## 4. Advanced Tuning (scipy.optimize)

**Warning:** Easy to overfit with small N.

### If implementing:
- Optimize: `OFFENSE_WEIGHT`, `DEFENSE_WEIGHT`, `HOME_COURT`, `NET_RATING_DIVISOR`
- Objective: minimize sum of squared error vs book lines
- Use train/test split (70/30) - don't trust train-only improvements

### Parameter bounds:
```python
OFFENSE_WEIGHT in [0.4, 0.8]  # DEFENSE = 1 - OFFENSE
HOME_COURT in [1.5, 3.5]
NET_RATING_DIVISOR in [1.5, 3.0]
```

**Recommendation:** Start with simple linear calibration first - gives 80% of the gain with minimal complexity.

---

## 5. Output Format

```json
{
  "home": "Lakers",
  "away": "Clippers",
  "predicted_total": 229.5,
  "predicted_spread": -6.2,
  "book_total": 228.5,
  "book_spread": -6.5,
  "total_diff": 1.0,
  "spread_diff": 0.3
}
```

This is the view needed to eyeball edges.

---

## Implementation Order

1. Implement linear calibration first
2. Watch how `a` and `b` evolve over a couple weeks
3. Only then decide if scipy.optimize tuning is worth it
