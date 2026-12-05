"""Wire Rope Selector - vertical hoist design (Chapter 2: Wire Rope)."""

import math

import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# Course constants
# ---------------------------------------------------------------------------
N_FACTOR = 3      # design multiplier
K_REQ = 5         # factor of safety
G = 10            # m/s^2
D_MAX_RATIO = 100 # largest sheave diameter, D <= 100 d

# Wire Rope Data table (d in cm, loads in kg)
ROPES = {
    "6x7":  {"nature": "Coarse",         "E": 0.9e6,  "Dp": 42, "w": 0.34,  "dw": 0.106, "A": 0.38, "Fu": 4800},
    "6x19": {"nature": "Flexible",       "E": 0.8e6,  "Dp": 30, "w": 0.37,  "dw": 0.063, "A": 0.38, "Fu": 5100},
    "6x37": {"nature": "Extra flexible", "E": 0.74e6, "Dp": 18, "w": 0.35,  "dw": 0.045, "A": 0.28, "Fu": 4800},
    "8x19": {"nature": "Flexible",       "E": 0.67e6, "Dp": 21, "w": 0.346, "dw": 0.050, "A": 0.35, "Fu": 4400},
}

# Applications (vertical lifting) taken from the "Use" column of the table
APPLICATIONS = {
    "Mine hoist":       ["6x19", "8x19"],
    "Elevator":         ["6x19", "6x37"],
    "Crane":            ["6x19", "6x37"],
    "Cargo hoist":      ["6x19", "8x19"],
    "Steel mill ladle": ["6x37"],
}

# Grooves of sheaves for steel wire ropes (mm)
GROOVE_COLS = ["Rope dia", "a", "b", "c", "e", "h", "l", "r", "r1", "r2", "r3", "r4"]
GROOVES = [
    [4.8, 22, 15, 5, 0.5, 12.5, 8, 4.0, 2.5, 2.0, 8, 6],
    [6.2, 22, 15, 5, 0.5, 12.5, 8, 4.0, 2.5, 2.0, 8, 6],
    [8.7, 28, 20, 6, 1.0, 15.0, 8, 5.0, 3.0, 2.5, 9, 6],
    [11.0, 40, 30, 7, 1.0, 25.0, 10, 8.5, 4.0, 3.0, 12, 8],
    [13.0, 40, 30, 7, 1.0, 25.0, 10, 8.5, 4.0, 3.0, 12, 8],
    [15.0, 40, 30, 7, 1.0, 25.0, 10, 8.5, 4.0, 3.0, 12, 8],
    [19.5, 55, 40, 10, 1.5, 30.0, 15, 12.0, 5.0, 5.0, 17, 10],
    [24.0, 65, 50, 10, 1.5, 37.5, 18, 14.5, 5.0, 5.0, 20, 15],
    [28.0, 80, 60, 12, 2.0, 45.0, 20, 17.0, 6.0, 7.0, 25, 15],
    [34.5, 90, 70, 15, 2.0, 55.0, 22, 20.0, 7.0, 8.0, 28, 20],
    [39.0, 110, 85, 18, 2.9, 65.0, 22, 25.0, 9.0, 10.0, 40, 30],
]


# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------
def ceil_to(x, step):
    """Round x up to the next multiple of step."""
    return math.ceil(round(x / step, 9)) * step


def loads(rope, W, L, a, d, D):
    p = ROPES[rope]
    Wr = p["w"] * d**2 * L
    Fa = W + Wr
    dw = p["dw"] * d
    Ar = p["A"] * d**2
    sigma_b = p["E"] * dw / D
    Fb = sigma_b * Ar
    Facc = Fa * a / G
    Feq = Fa + Fb + Facc
    Fu = p["Fu"] * d**2
    return {"Wr": Wr, "Fa": Fa, "dw": dw, "Ar": Ar, "sigma_b": sigma_b,
            "Fb": Fb, "Facc": Facc, "Feq": Feq, "Fu": Fu, "K": Fu / Feq}


def design(rope, W, L, a):
    p = ROPES[rope]
    Wd = W * N_FACTOR * K_REQ
    d_exact = math.sqrt(Wd / p["Fu"])          # cm
    d0 = ceil_to(d_exact, 0.1)                  # next mm
    d = d0
    d0_D_req = None

    # Rope weight grows with d^2 like Fu: beyond this length no diameter works
    if p["w"] * L * (1 + a / G) >= p["Fu"] / K_REQ:
        return None

    while True:
        D_min = p["Dp"] * d
        first = loads(rope, W, L, a, d, D_min)
        if first["K"] >= K_REQ:
            return {"rope": rope, "Wd": Wd, "d_exact": d_exact, "d0": d0, "d": d,
                    "D_min": D_min, "D": D_min, "first": first, "final": first,
                    "adjusted": False, "d0_D_req": d0_D_req}
        Fb_allow = first["Fu"] / K_REQ - first["Fa"] - first["Facc"]
        D_req = (ceil_to(p["E"] * first["dw"] * first["Ar"] / Fb_allow, 1)
                 if Fb_allow > 0 else math.inf)
        if d == d0:
            d0_D_req = D_req
        if D_req <= D_MAX_RATIO * d:
            D = max(D_req, D_min)
            final = loads(rope, W, L, a, d, D)
            return {"rope": rope, "Wd": Wd, "d_exact": d_exact, "d0": d0, "d": d,
                    "D_min": D_min, "D": D, "first": first, "final": final,
                    "adjusted": True, "Fb_allow": Fb_allow, "d0_D_req": d0_D_req}
        d = round(d + 0.1, 1)
        if d > 3 * d0:
            return None


def groove_dims(d_mm):
    for row in GROOVES:
        if row[0] >= d_mm:
            return "Table: Grooves of Sheaves for Steel Wire Ropes", dict(zip(GROOVE_COLS, row))
    dims = {"Rope dia": d_mm, "a": 2.7 * d_mm, "b": 2.1 * d_mm, "c": 0.4 * d_mm,
            "h": 1.6 * d_mm, "l": 0.75 * d_mm, "r": 0.53 * d_mm, "r1": 1.1 * d_mm}
    return "Wire rope sheave rim proportions", {k: round(v, 1) for k, v in dims.items()}


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def f(x, n=1):
    return f"{x:,.{n}f}".replace(",", "\\,")


def sci(x):
    m = x / 1e6
    return f"{m:g}\\times10^{{6}}"


def show_solution(res, W, L, V, t, a, length_label):
    p = ROPES[res["rope"]]
    r = res["first"]
    d = res["d"]

    st.markdown("#### Given Data")
    st.latex(rf"W = {f(W, 0)}\ \text{{kg}} \qquad {length_label} = {f(L, 0)}\ \text{{m}}")
    st.latex(rf"V = \frac{{{f(V, 0)}}}{{60}}\ \text{{m/s}} \qquad V_0 = 0")
    st.latex(rf"a = \frac{{V - V_0}}{{t}} = \frac{{{f(V, 0)}}}{{60 \times {f(t, 0)}}} = {a:.2f}\ \text{{m/s}}^2")

    st.markdown("#### Solution")

    st.markdown("**1 - Design load**")
    st.latex(rf"W_d = W \times 3 \times K = {f(W, 0)} \times 3 \times {K_REQ} = {f(res['Wd'], 0)}\ \text{{kg}}")

    st.markdown(f"**2 - Wire rope data ({res['rope']}, {p['nature']})**")
    st.latex(rf"E_r = {sci(p['E'])}\ \text{{kg/cm}}^2 \qquad D_p = {p['Dp']}d \qquad W_r = {p['w']}d^2")
    st.latex(rf"d_w = {p['dw']}d \qquad A_r = {p['A']}d^2 \qquad F_u = {f(p['Fu'], 0)}d^2")

    st.markdown("**3 - Rope diameter**")
    st.latex(rf"W_d = F_u \;\Rightarrow\; {f(res['Wd'], 0)} = {f(p['Fu'], 0)}\,d^2")
    st.latex(rf"d = {res['d_exact']:.2f}\ \text{{cm}} \approx {res['d_exact'] * 10:.1f}\ \text{{mm}} = {res['d0'] * 10:.0f}\ \text{{mm}}")
    if res["d"] != res["d0"]:
        dr = res["d0_D_req"]
        dr_txt = r"\infty" if math.isinf(dr) else rf"{f(dr, 0)}\ \text{{cm}}"
        st.latex(rf"\text{{At }} d = {res['d0'] * 10:.0f}\ \text{{mm}}:\ D_{{req}} = {dr_txt} > {D_MAX_RATIO}d"
                 rf"\;\Rightarrow\; d = {d * 10:.0f}\ \text{{mm}}")

    dd = f"{d:g}"
    st.markdown("**4 - Loads on the rope**")
    st.latex(rf"F_a = W + W_r = {f(W, 0)} + {p['w']} \times ({dd})^2 \times {f(L, 0)} = {f(r['Fa'])}\ \text{{kg}}")
    st.latex(rf"F_b = \sigma_b \times A_r = \frac{{E_r \times d_w}}{{D_p}} \cdot A_r")
    st.latex(rf"F_b = \frac{{{sci(p['E'])} \times {p['dw']} \times {dd}}}{{{p['Dp']} \times {dd}}} \times {p['A']}({dd})^2 = {f(r['Fb'])}\ \text{{kg}}")
    st.latex(rf"F_{{acc}} = \frac{{W + W_r}}{{g}} \cdot a = \frac{{{f(r['Fa'])}}}{{{G}}} \times {a:.2f} = {f(r['Facc'], 2)}\ \text{{kg}}")

    st.markdown("**5 - Equivalent load**")
    st.latex(rf"F_{{eq}} = F_a + F_b + F_{{acc}} = {f(r['Fa'])} + {f(r['Fb'])} + {f(r['Facc'], 2)} = {f(r['Feq'], 0)}\ \text{{kg}}")

    st.markdown("**6 - Factor of safety**")
    st.latex(rf"F_u = {f(p['Fu'], 0)}({dd})^2 = {f(r['Fu'], 0)}\ \text{{kg}}")
    sign = r"\geq" if r["K"] >= K_REQ else "<"
    st.latex(rf"K = \frac{{F_u}}{{F_{{eq}}}} = \frac{{{f(r['Fu'], 0)}}}{{{f(r['Feq'], 0)}}} = {r['K']:.2f}\ {sign}\ {K_REQ}")

    if res["adjusted"]:
        fin = res["final"]
        st.markdown("**7 - Sheave diameter adjustment**")
        st.latex(rf"F_{{b,allow}} = \frac{{F_u}}{{K}} - F_a - F_{{acc}} = \frac{{{f(r['Fu'], 0)}}}{{{K_REQ}}} - {f(r['Fa'])} - {f(r['Facc'], 2)} = {f(res['Fb_allow'])}\ \text{{kg}}")
        st.latex(rf"D = \frac{{E_r \cdot d_w \cdot A_r}}{{F_{{b,allow}}}} = \frac{{{sci(p['E'])} \times {fin['dw']:.4g} \times {fin['Ar']:.4g}}}{{{f(res['Fb_allow'])}}} = {f(res['D'], 0)}\ \text{{cm}}")
        st.latex(rf"F_b = \frac{{{sci(p['E'])} \times {fin['dw']:.4g}}}{{{f(res['D'], 0)}}} \times {fin['Ar']:.4g} = {f(fin['Fb'])}\ \text{{kg}}")
        st.latex(rf"F_{{eq}} = {f(fin['Fa'])} + {f(fin['Fb'])} + {f(fin['Facc'], 2)} = {f(fin['Feq'], 0)}\ \text{{kg}}")
        st.latex(rf"K = \frac{{{f(fin['Fu'], 0)}}}{{{f(fin['Feq'], 0)}}} = {fin['K']:.2f}\ \geq\ {K_REQ}")

    if res["final"]["K"] >= K_REQ:
        st.success("Design is safe.")
    else:
        st.error("Design is not safe.")


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Wire Rope Selector", page_icon="🪢", layout="wide")
st.title("Wire Rope Selector")
st.caption("Vertical hoist · Chapter 2: Wire Rope")

with st.sidebar:
    st.header("Inputs")
    app = st.selectbox("Application", list(APPLICATIONS.keys()))
    W = st.number_input("Load to be lifted, W (kg)", min_value=1.0, value=5500.0, step=100.0)
    if app == "Elevator":
        floors = st.number_input("Number of floors", min_value=1, value=10, step=1)
        floor_h = st.number_input("Floor height (m)", min_value=2.0, value=3.0, step=0.1)
        L = floors * floor_h
        length_label = "L"
        st.caption(f"Rope length L = {floors} × {floor_h:g} = {L:g} m")
    else:
        L = st.number_input("Depth / lift height, L (m)", min_value=1.0, value=300.0, step=10.0)
        length_label = "L_r"
    V = st.number_input("Rope speed, V (m/min)", min_value=1.0, value=500.0, step=10.0)
    t = st.number_input("Time to reach speed, t (s)", min_value=0.1, value=10.0, step=1.0)

a = round(V / 60 / t, 2)
results = [r for r in (design(rope, W, L, a) for rope in APPLICATIONS[app]) if r]
if not results:
    st.error(f"Design is not safe: no {' / '.join(APPLICATIONS[app])} rope reaches "
             f"K = {K_REQ} over L = {L:g} m within D ≤ {D_MAX_RATIO}d.")
    st.stop()
best = min(results, key=lambda r: (r["d"], r["D"]))

# Decision
st.subheader("Decision")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Selected rope", best["rope"])
c2.metric("Rope diameter, d", f"{best['d'] * 10:.0f} mm")
c3.metric("Sheave diameter, D", f"{best['D']:.0f} cm")
c4.metric("Factor of safety, K", f"{best['final']['K']:.2f}", f"required ≥ {K_REQ}", delta_color="off")
if best["final"]["K"] >= K_REQ:
    st.success(f"Design is safe: {best['rope']} wire rope, d = {best['d'] * 10:.0f} mm, sheave D = {best['D']:.0f} cm.")
else:
    st.error("Design is not safe.")

# Comparison
st.subheader("Rope type selection")
rows = []
for r in results:
    rows.append({
        "Rope": r["rope"],
        "Nature": ROPES[r["rope"]]["nature"],
        "d (mm)": round(r["d"] * 10),
        "D min (cm)": round(r["D_min"], 1),
        "K at D min": round(r["first"]["K"], 2),
        "D used (cm)": round(r["D"], 1),
        "Final K": round(r["final"]["K"], 2),
        "Selected": "✅" if r is best else "",
    })
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

# Solution
st.subheader("Solution steps")
names = [r["rope"] for r in results]
shown = st.selectbox("Show solution for", names, index=names.index(best["rope"]))
show_solution(next(r for r in results if r["rope"] == shown), W, L, V, t, a, length_label)

# Grooves
st.subheader("Sheave groove dimensions (mm)")
source, dims = groove_dims(best["d"] * 10)
st.caption(source)
st.dataframe(pd.DataFrame([dims]), hide_index=True, width="stretch")
