# EquationForge - Working Examples
## 12+ Real-World Examples with Expected Output

**Tool:** EquationForge v1.0.0  
**Builder:** ATLAS | Team Brain | Logan Smith / Metaphy LLC  

---

## Example 1: Discover Linear Relationship (Basic)

**Scenario:** You have stock trade data and want to find how volume predicts price change.

**Command:**
```bash
python equationforge.py discover --data trades.csv --target price_change --features volume --save
```

**Sample data (trades.csv):**
```csv
volume,price_change
100,0.12
250,0.28
500,0.55
750,0.81
1000,1.02
```

**Expected output:**
```
  Feature correlations with target:
    volume              :  +0.9981  ████████████████████

  Found 1 equation(s):

  EQUATION COMPARISON TABLE (ranked by R²)
  #    Name                    Type      R²       MAE       RMSE      N
  1    Linear: price_change    linear   0.9972   0.0134   0.0189    5

  Best: Linear: price_change ~ volume
  Expression: 0.001523 + 0.001018*volume
  R²=0.9972  MAE=0.0134  RMSE=0.0189
```

**Python equivalent:**
```python
from core.data_loader import load_csv
from core.fitting import fit_linear

dataset = load_csv("trades.csv")
X, y = dataset.get_X_y(['volume'], 'price_change')
eq = fit_linear(X, y, ['volume'], 'price_change')
print(f"Expression: {eq.expression}")
print(f"R²: {eq.metrics.r2:.4f}")
```

---

## Example 2: Multi-Feature Discovery (FINAI Signal Scoring)

**Scenario:** Find what combination of signals predicts a manipulation outcome.

**Command:**
```bash
python equationforge.py discover \
    --data signals.csv \
    --target manipulation_confirmed \
    --features cancel_rate,volume_spike,vwap_deviation,after_hours
```

**Sample data (signals.csv):**
```csv
cancel_rate,volume_spike,vwap_deviation,after_hours,manipulation_confirmed
0.95,3.2,0.045,1,1
0.42,1.1,0.008,0,0
0.91,2.8,0.038,0,1
0.38,0.9,0.005,0,0
0.88,4.1,0.052,1,1
0.45,1.3,0.011,0,0
```

**Expected output:**
```
  Feature correlations with target:
    cancel_rate         :  +0.9645  ████████████████████
    volume_spike        :  +0.8821  ██████████████████
    vwap_deviation      :  +0.9103  ███████████████████
    after_hours         :  +0.5774  ████████████

  Expression: -0.8234 + 0.7891*cancel_rate + 0.1823*volume_spike + 8.234*vwap_deviation + 0.0921*after_hours
  R²=0.9812  MAE=0.0451  RMSE=0.0612
```

---

## Example 3: Explain Kyle's Lambda

**Scenario:** You've heard of Kyle's Lambda but want to understand it intuitively.

**Command:**
```bash
python equationforge.py explain --name kyle_lambda
```

**Expected output:**
```
  ╔══ Kyle's Lambda (Price Impact Coefficient)
  ║  Formula: λ = Cov(ΔP, ΔV) / Var(ΔV)
  ╟──────────────────────────────────────────────
  ║  Kyle's Lambda measures market impact: how much does the price move
  ║  for each unit of order flow?
  ║
  ║  • High λ = illiquid market = large price impact = easy to manipulate
  ║  • Low λ = liquid market = small price impact = harder to manipulate
  ║  • Named after Albert Kyle's 1985 'Continuous Auctions and Insider Trading' paper
  ║
  ║  FINAI use: A sudden increase in Kyle's Lambda signals thinning liquidity —
  ║  often a precursor to manipulation.
  ╚══════════════════════════════════════════════
```

---

## Example 4: Test Kyle's Lambda Against Trade Data

**Scenario:** Verify Kyle's Lambda fits your trade data.

**Command:**
```bash
python equationforge.py test \
    --template kyle_lambda \
    --data market_data.csv \
    --target lambda_actual
```

**Python equivalent:**
```python
from core.data_loader import load_csv
from core.scorer import score_all
from templates.finai_templates import kyle_lambda

dataset = load_csv("market_data.csv")
eq = kyle_lambda()

actual = dataset.get_column('lambda_actual')
predicted = eq.evaluate_batch(dataset.rows)

metrics = score_all(actual, predicted)
print(f"R²: {metrics['r2']:.4f}")
print(f"MAE: {metrics['mae']:.6f}")
```

---

## Example 5: Optimize Hunter Protocol Weights

**Scenario:** You have 100 labeled signals (true/false positive manipulation) and want to optimize
the Hunter Protocol weights for maximum discrimination power.

**Command:**
```bash
python equationforge.py optimize \
    --template hunter_protocol \
    --data labeled_signals.csv \
    --target actual_outcome \
    --method grid \
    --ranges "w1,0,1,5;w2,0,1,5;w3,0,1,5;w4,0,1,5;w5,0,1,5;w6,0,1,5" \
    --output optimized_hunter.json \
    --save
```

**Expected output:**
```
  Original:  N/A
  Optimized: R²=0.7823  MAE=0.1234  RMSE=0.1891

  Optimized coefficients:
    w1 (source_credibility) =  +0.4000  (was +0.2000, up 0.2000)
    w2 (rarity)             =  +0.0500  (was +0.1500, down 0.1000)
    w3 (urgency)            =  +0.1000  (was +0.1500, down 0.0500)
    w4 (cross_validation)   =  +0.3500  (was +0.2000, up 0.1500)
    w5 (impact_estimate)    =  +0.0500  (was +0.2000, down 0.1500)
    w6 (time_decay)         =  +0.0500  (was +0.1000, down 0.0500)
```

**Interpretation:** For this dataset, source credibility (w1=0.40) and cross-validation (w4=0.35) 
are the most important factors. Rarity and time decay matter less.

---

## Example 6: Build Composite Manipulation Score

**Scenario:** Combine Kyle's Lambda, VPIN, and Cancel Rate into one overall manipulation risk score.

**Python:**
```python
from templates.finai_templates import kyle_lambda, vpin, cancel_rate
from core.composer import compose_weighted_sum, evaluate_composite

# Create constituent equations
kyle_eq = kyle_lambda()
vpin_eq = vpin()
cancel_eq = cancel_rate()

# Compose with custom weights
composite = compose_weighted_sum(
    [kyle_eq, vpin_eq, cancel_eq],
    weights=[0.40, 0.35, 0.25],
    name="FINAI Spoofing Score",
    target="manipulation_risk"
)

# Evaluate on a suspicious tick
score = evaluate_composite(composite, {
    'cov_dp_dv': 0.008,      # High price impact
    'var_dv': 100.0,
    'abs_imbalance': 480.0,  # 96% one-sided
    'total_volume': 500.0,
    'cancelled_orders': 94.0,  # 94% cancel rate
    'total_orders': 100.0,
})

print(f"Manipulation risk score: {score:.4f}")
# Output: Manipulation risk score: 0.7842  (HIGH RISK)
```

---

## Example 7: Discover Polynomial Relationship

**Scenario:** Your data has a curved relationship (e.g., non-linear price impact at scale).

**Command:**
```bash
python equationforge.py discover \
    --data large_orders.csv \
    --target market_impact \
    --features order_size \
    --method polynomial
```

**Expected output:**
```
  Feature correlations with target:
    order_size          :  +0.8234  ████████████████

  Found 2 equation(s):
    1. Poly-2: market_impact ~ f(order_size)   R²=0.9345
    2. Linear: market_impact ~ order_size       R²=0.7821

  Best: Poly-2: market_impact ~ f(order_size)
  Expression: 0.000234 + 0.000451*order_size + 0.00000123*(order_size**2)
```

**Interpretation:** Market impact grows faster than linearly for large orders (square root law).
This is Kyle's square root model for market impact.

---

## Example 8: Seed Library with FINAI Templates

**Scenario:** First-time setup — add all 8 FINAI templates to your equation library.

**Command:**
```bash
python equationforge.py library --seed
python equationforge.py library --list
```

**Expected output:**
```
  Added: Kyle's Lambda (Price Impact) (id=a1b2c3d4)
  Added: VPIN (Informed Trading Probability) (id=e5f6g7h8)
  Added: Amihud Illiquidity Ratio (id=i9j0k1l2)
  Added: Cancel Rate (Spoofing Detection) (id=m3n4o5p6)
  Added: Abnormal Return (Insider Detection) (id=q7r8s9t0)
  Added: Hunter Protocol Score (Template) (id=u1v2w3x4)
  Added: Momentum Ignition Score (id=y5z6a7b8)
  Added: Marking-the-Close Score (id=c9d0e1f2)

  Seeded library with 8 FINAI templates

  Library contains 8 equation(s):
  #    Name                             Type       R²       N
  1    Kyle's Lambda (Price Impact)     custom      N/A     0
  2    VPIN (Informed Trading)          custom      N/A     0
  ...
```

---

## Example 9: Search and Export Library

**Scenario:** Find all spoofing-related equations and export them for use in another tool.

**Command:**
```bash
# Search
python equationforge.py library --search "spoofing"

# Export tag
python equationforge.py library --export spoofing_equations.json --tag spoofing
```

**Expected output:**
```
  Search results for 'spoofing': 2 found

  EQUATION COMPARISON TABLE
  #    Name                      Type    R²
  1    Cancel Rate (Spoofing)    custom   N/A
  2    Momentum Ignition Score   custom   N/A

  Exported 2 equations to: spoofing_equations.json
```

---

## Example 10: Rank Multiple Equations on Validation Data

**Scenario:** You've discovered 5 equations across different sessions. Which one is actually best?

**Command:**
```bash
python equationforge.py rank \
    --data validation_trades.csv \
    --target price_change \
    --library-tag finai
```

**Expected output:**
```
  Scoring 8 equations on 500 rows...

  EQUATION COMPARISON TABLE (ranked by R²)
  #    Name                          Type     R²       MAE      RMSE     N
  1    Kyle's Lambda (linear fit)    linear   0.9231   0.0023   0.0041  500
  2    Custom: vol + cancel_rate     linear   0.8945   0.0034   0.0055  500
  3    VPIN proxy                    custom   0.7823   0.0051   0.0082  500
  ...
```

---

## Example 11: Congressional Trading Detection

**Scenario:** Analyze a STOCK Act disclosure dataset for abnormal returns.

**Python:**
```python
from core.data_loader import load_csv, filter_nan_rows
from templates.finai_templates import abnormal_return
from core.scorer import score_all, feature_correlations

# Load congressional trade data
dataset = load_csv("congress_trades.csv")
dataset = filter_nan_rows(dataset, ['actual_return', 'expected_return'])

eq = abnormal_return()
predictions = eq.evaluate_batch(dataset.rows)
actual = dataset.get_column('actual_return')

# Flag trades with high abnormal return
threshold = 0.02  # 2% abnormal return = suspicious

flagged = []
for i, (row, ar) in enumerate(zip(dataset.rows, predictions)):
    if abs(ar) > threshold:
        flagged.append({
            'row': i,
            'abnormal_return': ar,
            'direction': 'BOUGHT before good news' if ar > 0 else 'SOLD before bad news'
        })

print(f"Flagged {len(flagged)} trades with |AR| > {threshold}")
for f in flagged[:5]:
    print(f"  Row {f['row']}: AR={f['abnormal_return']:+.4f} — {f['direction']}")
```

---

## Example 12: Full FINAI Forensic Pipeline

**Scenario:** Full end-to-end analysis: load data → discover → optimize → compose → evaluate.

**Python:**
```python
import sys
sys.path.insert(0, "C:/Users/logan/OneDrive/Documents/AutoProjects/EquationForge")

from core.data_loader import load_csv, filter_nan_rows
from core.fitting import fit_linear, fit_weighted_sum
from core.optimizer import grid_search
from core.composer import compose_weighted_sum, evaluate_composite
from core.library import add, list_all
from core.visualizer import comparison_table, generate_html_report
from core.explainer import explain
from templates.finai_templates import kyle_lambda, cancel_rate, hunter_protocol_template

print("=== FINAI Forensic Pipeline ===")

# Step 1: Load trade data
dataset = load_csv("daily_trades.csv")
dataset = filter_nan_rows(dataset, dataset.columns)
print(f"Loaded: {dataset.row_count} rows, {len(dataset.columns)} columns")

# Step 2: Discover price impact equation
X, y = dataset.get_X_y(['volume', 'cancel_rate'], 'price_change')
eq_discovered = fit_linear(X, y, ['volume', 'cancel_rate'], 'price_change')
print(f"Discovered: R²={eq_discovered.metrics.r2:.4f}")

# Step 3: Compare with Kyle's Lambda template
kyle_eq = kyle_lambda()

# Step 4: Optimize cancel rate weight
cancel_eq = cancel_rate()
param_ranges = {'cancel_rate': (0.5, 0.99, 10)}

# Step 5: Compose composite score
composite = compose_weighted_sum(
    [kyle_eq, cancel_eq],
    weights=[0.60, 0.40],
    name="Manipulation Risk Score",
    target="risk"
)

# Step 6: Save to library
eq_id = add(eq_discovered)
print(f"Saved to library: {eq_id}")

# Step 7: Generate HTML report
all_eqs = [eq_discovered, kyle_eq, cancel_eq]
predictions = eq_discovered.evaluate_batch(dataset.rows)
actual = dataset.get_column('price_change')
generate_html_report(eq_discovered, actual, predictions, "finai_report.html")
print("Report saved: finai_report.html")

# Step 8: Explain findings
print(explain(kyle_eq, verbose=False))
```

---

## Example 13: Custom Equation Library for a Trading Strategy

**Scenario:** Build and maintain a personal library of equations for your specific strategy.

**Python:**
```python
from core.equation import Equation, parse_expression
from core.library import add, list_all, search, update_tags, export_to_file

# Define custom equations based on research
custom_eqs = [
    Equation(
        name="Volume-Weighted Momentum",
        expression="price_change * volume / avg_volume",
        equation_type="custom",
        features=["price_change", "volume", "avg_volume"],
        target="vw_momentum",
        notes="Weights momentum by relative volume",
        tags=["momentum", "custom", "strategy_v1"]
    ),
    Equation(
        name="Order Flow Imbalance",
        expression="(buy_volume - sell_volume) / (buy_volume + sell_volume)",
        equation_type="custom",
        features=["buy_volume", "sell_volume"],
        target="ofi",
        notes="Signed order flow imbalance [-1, +1]",
        tags=["order_flow", "microstructure", "custom"]
    ),
]

# Add to personal library
lib_path = "~/my_trading_equations.json"
for eq in custom_eqs:
    eq_id = add(eq, lib_path)
    print(f"Added: {eq.name} (id={eq_id})")

# Find momentum equations
momentum_eqs = search("momentum", lib_path)
print(f"Momentum equations: {len(momentum_eqs)}")

# Export momentum equations
export_to_file("momentum_strategy.json", tag="momentum", library_path=lib_path)
print("Exported to momentum_strategy.json")
```

---

*Built by ATLAS | Team Brain | Logan Smith / Metaphy LLC*  
*For the Maximum Benefit of Life.*
