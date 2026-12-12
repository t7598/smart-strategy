"""Smart-Strategy rule engine v0 (follows Emir's methodology tab, Tables 4.2-4.13).
ASSUMPTIONS marked [A] are NOT in the methodology text and must be confirmed:
 [A1] near_term_liquidity = Q5 in {A,B};  irregular_contrib = Q16 in {A,B};  rapid_deploy = Q18 == D
 [A2] 'Restrict risky exposure' for liquidity = one level down (floor Low)
 [A3] W5 sentence was cut off in the source; completed as 'not a signal by itself to buy or sell'
 [A4] consistency rule: with near-term liquidity need, deployment-flexibility / capital-addition guidance is suppressed
 [A5] W6-W10 from the earlier document are not in the tab and are not implemented"""
SC = {"A": 0, "B": 33, "C": 67, "D": 100}
DIMS = ["RT", "IH", "ID", "PCT", "IDB", "CAB", "MDB"]
LV, POS = ["Low", "Medium", "High"], ["Small", "Moderate", "Large"]

def level(sum3, cuts=(100, 200)):
    """Exact integer rule: mean<=100/3  <=>  sum<=100 ; mean<=200/3 <=> sum<=200."""
    return 0 if sum3 <= cuts[0] else 1 if sum3 <= cuts[1] else 2

def score(ans, cuts=(100, 200)):
    s = {d: sum(SC[ans[f"Q{3*i+j}"]] for j in (1, 2, 3)) for i, d in enumerate(DIMS)}
    lv = {d: level(s[d], cuts) for d in DIMS}
    fl = {"liq": ans["Q5"] in "AB", "irr": ans["Q16"] in "AB", "rapid": ans["Q18"] == "D"}   # [A1]
    return s, lv, fl

def recommend(lv, fl):
    RT, IH, ID, PCT, IDB, CAB, MDB = (lv[d] for d in DIMS)
    trace = []
    # ---- categorical (most restrictive rule wins; no stacking) ----
    e = [("C0", RT)]; p = [("C0", RT)]
    if ID == 0: e.append(("A1", max(RT-1, 0))); p.append(("P1", max(RT-1, 0)))
    if ID == 0 and IDB == 0: e.append(("A2", 0)); p.append(("P3", 0))
    if IDB == 0: p.append(("P2", max(RT-1, 0)))
    if fl["liq"]: e.append(("A3", max(RT-1, 0)))                     # [A2]
    exp = min(v for _, v in e); pos = min(v for _, v in p)
    trace += [(r, "exposure", LV[v]) for r, v in e if r != "C0" and v < RT]
    trace += [(r, "position", POS[v]) for r, v in p if r != "C0" and v < RT]
    out = {"exposure": LV[exp], "lower_risk": LV[2-exp], "position": POS[pos], "baseline": LV[RT]}
    # ---- qualitative ----
    q = []
    def add(i, area, t): q.append((i, area, t))
    if PCT == 2: add("Q1", "Diversification", "Encourage diversification across different investments and sectors.")
    if PCT == 2 and (RT == 0 or IDB == 0): add("Q2", "Diversification", "Highlight concentration risks and inconsistencies with investor characteristics.")
    if PCT == 0: add("Q3", "Diversification", "Encourage continued diversification while considering correlated asset risks.")
    if fl["irr"]: add("Q4", "Cash Reserve", "Maintain a cash reserve to preserve financial flexibility.")
    if fl["liq"]: add("Q5", "Cash Reserve", "Keep capital required in the near future sufficiently liquid.")
    if fl["irr"] and MDB == 2: add("Q6", "Cash Reserve", "Avoid exhausting cash reserves during market declines.")
    if ID == 0: add("Q7", "Capital Deployment", "Encourage planned and gradual capital deployment.")
    if IDB == 0: add("Q8", "Capital Deployment", "Evaluate investment opportunities before committing capital.")
    if fl["irr"] and fl["rapid"]: add("Q9", "Capital Deployment", "Avoid committing all available capital immediately.")
    if ID == 2 and IDB == 2: add("Q10", "Capital Deployment", "Allow greater deployment flexibility within established risk limits.")
    if ID == 0 or IDB == 0: add("Q11", "Exit Strategy", "Define exit conditions and circumstances that invalidate the investment rationale.")
    if RT == 0: add("Q12", "Exit Strategy", "Establish acceptable loss conditions before investing.")
    if IH == 0: add("Q13", "Exit Strategy", "Define exit conditions consistent with the intended holding period.")
    if IH == 2: add("Q14", "Exit Strategy", "Distinguish temporary price declines from deterioration in the original investment rationale.")
    if MDB == 2 and (ID == 0 or IDB == 0): add("Q15", "Market Downturn", "Avoid unplanned capital additions and decisions based solely on falling prices.")
    if MDB == 2 and ID == 2 and IDB == 2: add("Q16", "Market Downturn", "Consider controlled capital additions if the investment rationale remains valid and risk limits are respected.")
    if MDB == 0 and IH == 2: add("Q17", "Market Downturn", "Reassess the causes of market declines before making reactive decisions.")
    if fl["liq"]:                                                          # [A4]
        q = [x for x in q if x[0] not in ("Q10", "Q16")]
    # ---- warnings (consolidated by text) ----
    w = []
    if RT == 2 and ID == 0: w.append(("W1", "High risk exposure without sufficient investment discipline may lead to uncontrolled losses."))
    if RT == 0 and PCT == 2: w.append(("W2", "Concentrated positions may conflict with the investor's risk tolerance."))
    if PCT == 2 and IDB == 0: w.append(("W3", "Large positions without structured evaluation may increase concentration risk."))
    if IH == 2 and ID == 0: w.append(("W4", "Long-term investing should not replace systematic monitoring and predefined exit conditions."))
    if MDB == 2 and IDB == 0: w.append(("W5", "Declining prices should not automatically be treated as a signal to buy or sell."))   # [A3]
    out.update(qualitative=q, warnings=list(dict(((t, (i, t)) for i, t in w)).values()), trace=trace)
    return out
