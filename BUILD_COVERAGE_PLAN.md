# BUILD COVERAGE PLAN - EquationForge v1.0.0
## Phase 1 Output | BUILD_PROTOCOL_V1.md Compliant

**Date:** March 6, 2026  
**Builder:** ATLAS (Cursor Sonnet 4.5)  
**Requested By:** FORGE (spec), Logan Smith (original concept)  
**Tool Name:** EquationForge  
**Request ID:** TOOL_REQ_EQUATIONFORGE_001  
**Trophy Potential:** 120 points  
**Private Tool:** YES (FINAI ecosystem, no GitHub publish)  
**Classification:** Tier 2 Complex Build  

---

## PROJECT SCOPE

### Logan's Original Insight
> "Maybe you should build a tool that builds the needed equations... a massive data-set linear 
> equation is like bringing a magnet to find your needle in a haystack"

EquationForge is the **mathematical pattern finder** for Team Brain's FINAI forensic system. Where 
RegexLab finds text patterns, EquationForge finds **numerical relationships** — automatically 
discovering, testing, ranking, and optimizing mathematical equations from raw data.

### What EquationForge Does
1. **DISCOVER** — Feed it data, it finds equations that describe the relationships
2. **TEST** — Validate equation fitness (R², MAE, accuracy) on new data  
3. **RANK** — Compare multiple equations, find the best predictor
4. **OPTIMIZE** — Given an equation template, find optimal coefficients
5. **COMPOSE** — Combine equations into composite scoring functions
6. **VISUALIZE** — Plot fit quality, residuals, feature importance (ASCII for zero deps)
7. **EXPLAIN** — Plain-English explanation of what each equation term means
8. **LIBRARY** — Manage a versioned equation library with tags and metadata

---

## SUCCESS CRITERIA

| Criterion | Target | Minimum |
|-----------|--------|---------|
| All 8 commands functional | 100% | 100% |
| Test suite passing | 100% | 99% |
| Unit tests | 15+ | 10 |
| Integration tests | 8+ | 5 |
| README length | 500+ lines | 400 lines |
| Working examples | 12+ | 10 |
| Zero external deps (core) | YES | YES |
| All 6 quality gates pass | YES | YES |
| Build report created | YES | YES |
| Synapse announcement | YES | YES |

---

## INTEGRATION POINTS

### Required Integrations
| System | Integration Type | Purpose |
|--------|-----------------|---------|
| CSVQuery | Data loading | Load CSV/JSON datasets for equation discovery |
| FINAI hunter_scoring.py | Equation consumers | Pre-built templates for Kyle's Lambda, VPIN |
| ConfigManager | Configuration | Store default settings, equation library path |

### Optional Integrations
| System | Trigger | Benefit |
|--------|---------|---------|
| numpy | If available | Faster matrix operations for least-squares fitting |
| scipy | If available | Gradient descent optimization (fallback: grid search) |

### Graceful Degradation
- numpy not present → pure Python matrix math (slower, still correct)
- scipy not present → grid search optimization (exhaustive, still finds optimum)
- matplotlib not present → ASCII visualization (always available)

---

## ARCHITECTURE OVERVIEW

```
equationforge/
├── equationforge.py          # Main CLI entrypoint
├── core/
│   ├── __init__.py
│   ├── data_loader.py         # CSV/JSON loading + validation
│   ├── equation.py            # Equation dataclass + serialization
│   ├── fitting.py             # Least-squares, polynomial, weighted sum fitting
│   ├── symbolic_regression.py # Genetic programming engine (zero deps)
│   ├── optimizer.py           # Coefficient optimization (grid/gradient)
│   ├── scorer.py              # R², MAE, MSE, accuracy metrics
│   ├── composer.py            # Combine equations into composites
│   ├── visualizer.py          # ASCII plots + HTML report generation
│   ├── explainer.py           # Plain-English equation explanations
│   └── library.py             # JSON equation store with versioning
├── templates/
│   └── finai_templates.py     # Pre-built: Kyle's Lambda, VPIN, Amihud, etc.
└── test_equationforge.py      # Comprehensive test suite
```

---

## DELTA CHANGE DETECTION PHILOSOPHY (Applied)

Per Logan's principle: **START SIMPLE**.

Discovery engine tiers:
1. **Linear regression** (simplest, always try first)
2. **Polynomial regression** (add when linear R² < 0.7)
3. **Weighted sum optimization** (for composite scores)
4. **Symbolic regression** (genetic programming, most powerful, last resort)

This means 90% of FINAI use cases (fitting Kyle's Lambda, optimizing Hunter Protocol weights) will 
use fast linear algebra — no genetic programming overhead needed.

---

## RISK REGISTER

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Symbolic regression slow on large datasets | Medium | Medium | Default to linear first; SR only if user requests |
| numpy not available on target system | Low | Low | Pure Python fallback implemented |
| Overfitting on small samples | Medium | High | R² adjusted reported; cross-validation built in |
| Library corruption (bad JSON) | Low | High | Schema validation + atomic writes |
| Equation evaluation security (eval()) | Medium | High | ast.literal_eval + restricted namespace for safe eval |

---

## FINAI STRATEGIC VALUE

This tool directly enables:
- **Kyle's Lambda auto-discovery**: Feed trade data, let EquationForge rediscover the formula
- **Hunter Protocol optimization**: Optimize weights w1...w6 for maximum signal separation
- **New detection equations**: Discover patterns human analysts haven't thought of yet
- **Spoofing detection**: Find the exact cancel_rate threshold that separates spoofing from normal
- **Congressional trading**: Build equations for abnormal return patterns post-disclosure

---

## PHASED DELIVERY

### Phase 1 (This Build - Core)
- 8 CLI commands functional
- 6 equation types: linear, polynomial, weighted sum, exponential, logarithmic, power law
- FINAI pre-built templates (Kyle's Lambda, VPIN, Amihud)
- Full test suite
- Complete documentation

### Phase 2 (Future Enhancement)
- Symbolic regression engine (genetic programming)
- Online/streaming updates (Bayesian coefficient updates)
- Integration with live FINAI data feeds
- Web visualization output

---

## QUALITY GATE PRE-ASSESSMENT

| Gate | Projected | Plan to Achieve |
|------|-----------|----------------|
| TEST | PASS | 15+ unit, 8+ integration, 100% passing |
| DOCS | PASS | README 500+ lines, all commands documented |
| EXAMPLES | PASS | 12+ examples with real FINAI context |
| ERRORS | PASS | All edge cases (empty data, bad equations, missing cols) |
| QUALITY | PASS | Type hints, docstrings, clean architecture |
| BRANDING | PASS | ATLAS builder credit, Logan/Metaphy LLC, FINAI branding |

---

## BUILD TIMELINE ESTIMATE

| Phase | Estimated Time |
|-------|---------------|
| Phase 1 (Coverage Plan) | Complete |
| Phase 2 (Tool Audit) | 30 min |
| Phase 3 (Architecture) | 30 min |
| Phase 4 (Implementation) | 4-5 hours |
| Phase 5 (Testing) | 1.5 hours |
| Phase 6 (Documentation) | 1.5 hours |
| Phase 7 (Quality Gates) | 30 min |
| Phase 8 (Build Report) | 30 min |
| Phase 9 (Deployment) | 30 min |
| **Total** | **~9.5 hours** |

---

**Coverage Plan Quality: 99%+**
**Approved to proceed to Phase 2: Tool Audit**

---
*Built by ATLAS | Team Brain | Logan Smith / Metaphy LLC*  
*For the Maximum Benefit of Life.*
