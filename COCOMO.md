# COCOMO — Constructive Cost Model

## What is COCOMO?

COCOMO (Constructive Cost Model) is an algorithmic software cost estimation model developed by Barry W. Boehm and first published in his 1981 book *Software Engineering Economics*. It uses the estimated size of a software project — measured in thousands of lines of code (KLOC) — to predict the **effort** required (in person-months) and the **development schedule** (in months).

COCOMO remains one of the most widely used and studied cost estimation models in software engineering, valued for its transparency: every input and output is visible, and the underlying formulas are fully open.

---

## Why KLOC?

Lines of code is an imperfect but practical size metric. It is:

- **Estimable early** — even before a line is written, experienced developers can estimate the scale of a system.
- **Consistent** — it scales predictably with complexity across similar project types.
- **Measurable** — once a project is complete, actual KLOC can be counted and used to calibrate future estimates.

---

## The Three Project Types

COCOMO defines three project modes, each reflecting a different level of complexity, team familiarity, and rigidity of requirements:

| Type | Description | Typical Example |
|---|---|---|
| **Organic** | Small team, well-understood problem, flexible requirements | Internal business tool, payroll system |
| **Semi-detached** | Mixed experience team, some novel elements, moderate constraints | Inventory system, compiler |
| **Embedded** | Highly constrained, tight hardware/software integration, novel problem | Avionics software, real-time control system |

---

## The Formulas

COCOMO uses two core equations:

### Effort
```
Effort (PM) = a × KLOC^b
```
**Person-months** — the total labour required across the project.

### Schedule
```
Time (months) = c × Effort^d
```
**Months** — how long the project will take with an optimal team size.

### Average Staff
```
Avg Staff = Effort ÷ Time
```
The typical number of people needed at any point during the project.

---

## Coefficients by Project Type

| Type | a | b | c | d |
|---|---|---|---|---|
| Organic | 2.4 | 1.05 | 2.5 | 0.38 |
| Semi-detached | 3.0 | 1.12 | 2.5 | 0.35 |
| Embedded | 3.6 | 1.20 | 2.5 | 0.32 |

- **a and b** control how effort scales with size. A higher `b` means effort grows super-linearly — larger projects are disproportionately more expensive.
- **c and d** control the schedule compression. A lower `d` means schedule does not compress as much even with more people (reflecting Brooks' Law: adding people to a late project makes it later).

---

## Worked Example

**Scenario:** A college wants a student attendance system.

- Estimated size: **32 KLOC**
- Project type: **Organic** (small team, familiar domain)

**Step 1 — Effort:**
```
Effort = 2.4 × 32^1.05
       = 2.4 × 38.1
       ≈ 91.5 person-months
```

**Step 2 — Schedule:**
```
Time = 2.5 × 91.5^0.38
     = 2.5 × 5.56
     ≈ 13.9 months
```

**Step 3 — Average Staff:**
```
Avg Staff = 91.5 ÷ 13.9 ≈ 7 people
```

So the project requires roughly **91.5 person-months of effort**, delivered over **13.9 months** by an average team of **7 people**.

---

## How COCOMO Helps Project Cost Estimation

### 1. Early Estimates Without Detailed Design
COCOMO only needs a size estimate (KLOC), which can be made at the requirements or early design phase — long before architecture or code exists. This enables budget and timeline planning from the very start of a project.

### 2. Effort Translates Directly to Cost
Once effort (person-months) is known, cost follows immediately:

```
Cost = Effort × Cost per Person-Month
```

If a developer costs £5,000/month, 91.5 PM becomes a **£457,500** estimate. This is the foundation of bottom-up project budgeting.

### 3. Schedule Is Derived, Not Guessed
Rather than assuming a deadline and asking how many people are needed (which leads to the Brooks' Law trap), COCOMO derives the *optimal* schedule from the effort estimate. This gives project managers a realistic baseline before stakeholder pressure distorts it.

### 4. Risk Visibility Through Sensitivity Analysis
Because the formula is explicit, managers can immediately see what happens if the scope grows:

- **32 KLOC → 50 KLOC** (scope creep of +56%): effort increases ~80%, cost increases similarly.
- This non-linear scaling (b > 1) is why scope control is critical — a small increase in features costs disproportionately more.

### 5. Supports Contingency Planning
COCOMO estimates are point estimates, not guarantees. Knowing the formula lets teams apply a structured contingency buffer (typically 10–20%) on top of the base estimate to account for:
- Estimation uncertainty in KLOC
- Team productivity variation
- Requirements change

### 6. Benchmarking and Calibration
Real projects that use COCOMO can record actual effort vs. estimated effort at completion. Over time, organisations can calibrate the `a` and `b` coefficients to match their specific context — producing estimates that become more accurate with each completed project.

---

## Limitations

- **KLOC is hard to estimate for novel systems** — no prior codebase to compare against.
- **It assumes homogeneous productivity** — team skill variation is not captured in basic COCOMO.
- **It does not account for technology** — a Python web app and a C embedded system of the same KLOC have very different development costs.
- **COCOMO II** (1995 update) addresses some of these by adding cost drivers and scale factors, but requires more inputs.

---

## Reference

Boehm, B. W. (1981). *Software Engineering Economics*. Prentice Hall.

Boehm, B. W. et al. (2000). *Software Cost Estimation with COCOMO II*. Prentice Hall.
