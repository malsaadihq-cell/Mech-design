"""Wire Rope Selector - vertical hoist design (Chapter 2: Wire Rope)."""

import math

import altair as alt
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

# Colors
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GOOD, BAD = "#008a17", "#ec4647"
INK, MUTED, LINE = "#1f2937", "#6b7280", "#d8dee8"
SERIES = [BLUE, ORANGE]

st.markdown(f"""
<style>
.block-container {{padding-top: 2rem; max-width: 1250px;}}
h1, h2, h3, h4 {{color: {INK};}}
.card {{background:#ffffff; border:1px solid {LINE}; border-radius:12px;
        padding:14px 18px; box-shadow:0 1px 2px rgba(16,24,40,.04);}}
.card .lbl {{color:{MUTED}; font-size:.85rem; margin-bottom:4px;}}
.card .val {{color:{INK}; font-size:1.7rem; font-weight:700; line-height:1.2;}}
.card .sub {{color:{MUTED}; font-size:.8rem; margin-top:2px;}}
.verdict {{border-radius:12px; padding:12px 18px; font-weight:600; margin-top:12px;
           border:1px solid; font-size:1.02rem;}}
.verdict.ok {{background:#ecf7ee; border-color:#b9e2c0; color:{GOOD};}}
.verdict.no {{background:#fdeeee; border-color:#f5c2c2; color:#b42324;}}
div[data-testid="stTabs"] button p {{font-size:1rem; font-weight:600;}}
</style>
""", unsafe_allow_html=True)


def card(col, label, value, sub=""):
    col.markdown(f'<div class="card"><div class="lbl">{label}</div>'
                 f'<div class="val">{value}</div><div class="sub">{sub}</div></div>',
                 unsafe_allow_html=True)


def style_chart(ch, height):
    return (ch.properties(height=height, background="#ffffff")
            .configure_view(stroke=None)
            .configure_axis(gridColor="#eef1f5", domainColor=LINE, tickColor=LINE,
                            labelColor=MUTED, titleColor=INK, labelFontSize=12,
                            titleFontSize=13, titleFontWeight=600)
            .configure_legend(labelColor=INK, titleColor=INK, orient="top",
                              labelFontSize=12, titleFontSize=12))


def chart_k_vs_D(results):
    rows, marks = [], []
    for r in results:
        p = ROPES[r["rope"]]
        d = r["d"]
        for ratio in range(15, D_MAX_RATIO + 1):
            D = ratio * d
            rows.append({"Rope": r["rope"], "D (cm)": D, "D/d": ratio,
                         "K": loads(r["rope"], W, L, a, d, D)["K"]})
        marks.append({"Rope": r["rope"], "D (cm)": r["D_min"], "K": r["first"]["K"],
                      "Point": "Table minimum D"})
        if r["adjusted"]:
            marks.append({"Rope": r["rope"], "D (cm)": r["D"], "K": r["final"]["K"],
                          "Point": "Adjusted D"})
    df, dm = pd.DataFrame(rows), pd.DataFrame(marks)
    names = [r["rope"] for r in results]
    color = alt.Color("Rope:N", scale=alt.Scale(domain=names, range=SERIES[:len(names)]),
                      legend=alt.Legend(title="Rope"))
    x = alt.X("D (cm):Q", title="Sheave diameter, D (cm)")
    y = alt.Y("K:Q", title="Factor of safety, K", scale=alt.Scale(zero=False))
    hover = alt.selection_point(fields=["D (cm)"], nearest=True, on="pointerover",
                                empty=False, clear="pointerout")
    lines = alt.Chart(df).mark_line(strokeWidth=2.5).encode(x=x, y=y, color=color)
    hits = alt.Chart(df).mark_point(opacity=0, size=200).encode(
        x=x, y=y, color=color,
        tooltip=["Rope", alt.Tooltip("D (cm):Q", format=".0f"), "D/d",
                 alt.Tooltip("K:Q", format=".2f")]).add_params(hover)
    dots = alt.Chart(df).mark_circle(size=70).encode(x=x, y=y, color=color).transform_filter(hover)
    pts = alt.Chart(dm).mark_point(size=180, filled=True, stroke="#ffffff", strokeWidth=2).encode(
        x=x, y=y, color=color,
        shape=alt.Shape("Point:N", scale=alt.Scale(domain=["Table minimum D", "Adjusted D"],
                                                   range=["circle", "diamond"]),
                        legend=alt.Legend(title="")),
        tooltip=["Rope", "Point", alt.Tooltip("D (cm):Q", format=".0f"),
                 alt.Tooltip("K:Q", format=".2f")])
    rule = alt.Chart(pd.DataFrame({"K": [K_REQ]})).mark_rule(
        color=INK, strokeDash=[6, 4], strokeWidth=1.5).encode(y="K:Q")
    label = alt.Chart(pd.DataFrame({"K": [K_REQ], "t": [f"Required K = {K_REQ}"]})).mark_text(
        align="left", dx=6, dy=-8, color=INK, fontSize=12, fontWeight=600).encode(
        y="K:Q", x=alt.value(0), text="t:N")
    return style_chart(alt.layer(lines, hits, dots, pts, rule, label), 340)


def chart_loads(res):
    cases = [("At table minimum D", res["first"])]
    if res["adjusted"]:
        cases.append(("At adjusted D", res["final"]))
    rows = []
    for case, r in cases:
        for i, (name, key) in enumerate([("Axial Fa", "Fa"), ("Bending Fb", "Fb"),
                                         ("Accel. Facc", "Facc")]):
            rows.append({"Case": case, "Load": name, "kg": r[key], "order": i})
    df = pd.DataFrame(rows)
    order = ["Axial Fa", "Bending Fb", "Accel. Facc"]
    bars = alt.Chart(df).mark_bar(height=34, stroke="#ffffff", strokeWidth=2,
                                  cornerRadiusEnd=4).encode(
        y=alt.Y("Case:N", title=None, sort=[c for c, _ in cases]),
        x=alt.X("sum(kg):Q", title="Load on rope (kg)"),
        color=alt.Color("Load:N", scale=alt.Scale(domain=order, range=[BLUE, ORANGE, AQUA]),
                        legend=alt.Legend(title="", columns=3, symbolType="square")),
        order=alt.Order("order:Q"),
        tooltip=["Case", "Load", alt.Tooltip("kg:Q", format=",.0f")])
    allow = res["first"]["Fu"] / K_REQ
    rule = alt.Chart(pd.DataFrame({"x": [allow]})).mark_rule(
        color=INK, strokeDash=[6, 4], strokeWidth=1.5).encode(x="x:Q")
    label = alt.Chart(pd.DataFrame({"x": [allow], "t": [f"Allowed Feq = Fu/{K_REQ} = {allow:,.0f} kg"]})).mark_text(
        align="right", dx=-6, dy=-6, color=INK, fontSize=12, fontWeight=600, baseline="bottom").encode(
        x="x:Q", y=alt.value(0), text="t:N")
    return style_chart(alt.layer(bars, rule, label), 80 + 60 * len(cases))



def diagram_svg(app, res, W, L, a, floors=None):
    """Hoist schematic (left) and free body diagram (right) drawn from the real values."""
    fin = res["final"]
    d_mm = res["d"] * 10
    Wr, Facc, Fb = fin["Wr"], fin["Facc"], fin["Fb"]
    T = W + Wr + Facc
    kg = lambda v: f"{v:,.0f} kg"

    def arrow(x1, y1, x2, y2, color, dash=False, w=3):
        da = ' stroke-dasharray="7 5"' if dash else ""
        mid = {BLUE: "aB", ORANGE: "aO", AQUA: "aA", INK: "aI"}[color]
        return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
                f'stroke-width="{w}"{da} marker-end="url(#{mid})"/>')

    def text(x, y, s, size=13, color=INK, anchor="start", weight=400):
        return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

    o = []
    # ---------------- Left panel: the hoist ----------------
    o.append(text(20, 28, "Hoist system", 15, INK, weight=700))
    sx, sy, sr = 220, 82, 30              # sheave
    top, bottom = 140, 540                # shaft
    cx0, cx1 = 212, 288                   # cage
    cage_h = 52
    cage_top = bottom - 6 - cage_h
    # head frame
    o.append(f'<line x1="{sx-60}" y1="{sy-sr-14}" x2="{sx+60}" y2="{sy-sr-14}" stroke="{INK}" stroke-width="4"/>')
    o.append(f'<line x1="{sx}" y1="{sy-sr-14}" x2="{sx}" y2="{sy}" stroke="{INK}" stroke-width="2"/>')
    # drum
    o.append(f'<circle cx="95" cy="150" r="24" fill="#ffffff" stroke="{INK}" stroke-width="2.5"/>')
    o.append(f'<circle cx="95" cy="150" r="4" fill="{INK}"/>')
    o.append(text(95, 192, "Drum", 12, MUTED, "middle"))
    o.append(f'<line x1="{sx-sr}" y1="{sy}" x2="95" y2="126" stroke="#4b5563" stroke-width="3"/>')
    # sheave
    o.append(f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="#ffffff" stroke="{ORANGE}" stroke-width="3.5"/>')
    o.append(f'<circle cx="{sx}" cy="{sy}" r="4" fill="{INK}"/>')
    o.append(text(sx + sr + 12, sy - 6, "Sheave", 12, MUTED))
    o.append(text(sx + sr + 12, sy + 12, f"D = {res['D']:.0f} cm", 14, ORANGE, weight=700))

    # shaft / building
    if app == "Elevator" and floors:
        n = int(floors)
        labels = list(range(n + 1)) if n <= 12 else [0, 1, 2, 3, None, n - 2, n - 1, n]
        k = len(labels) - 1
        for i, lab in enumerate(labels):
            y = bottom - i * (bottom - top) / k
            if lab is None:
                o.append(text(160, y + 5, "⋮", 18, MUTED, "middle"))
                continue
            o.append(f'<line x1="150" y1="{y:.1f}" x2="304" y2="{y:.1f}" stroke="#c7cfdb" stroke-width="1.5"/>')
            name = "G" if lab == 0 else str(lab)
            o.append(text(142, y + 4, name, 11, MUTED, "end"))
        o.append(text(150, bottom + 22, f"{n} floors × {L / n:g} m", 12, MUTED))
        o.append(f'<rect x="196" y="{top}" width="108" height="{bottom-top}" fill="none" stroke="{INK}" stroke-width="1.5"/>')
    else:
        o.append(f'<line x1="140" y1="{top}" x2="196" y2="{top}" stroke="{INK}" stroke-width="2"/>')
        o.append(f'<line x1="304" y1="{top}" x2="360" y2="{top}" stroke="{INK}" stroke-width="2"/>')
        for x in range(142, 196, 9):
            o.append(f'<line x1="{x}" y1="{top}" x2="{x-7}" y2="{top+8}" stroke="{MUTED}" stroke-width="1"/>')
        for x in range(306, 360, 9):
            o.append(f'<line x1="{x}" y1="{top}" x2="{x-7}" y2="{top+8}" stroke="{MUTED}" stroke-width="1"/>')
        o.append(text(150, top - 8, "Ground", 11, MUTED))
        o.append(f'<line x1="196" y1="{top}" x2="196" y2="{bottom}" stroke="{INK}" stroke-width="1.5"/>')
        o.append(f'<line x1="304" y1="{top}" x2="304" y2="{bottom}" stroke="{INK}" stroke-width="1.5"/>')
        o.append(f'<line x1="196" y1="{bottom}" x2="304" y2="{bottom}" stroke="{INK}" stroke-width="1.5"/>')

    # rope
    o.append(f'<line x1="{sx+sr}" y1="{sy}" x2="{sx+sr}" y2="{cage_top}" stroke="#4b5563" stroke-width="3"/>')
    # cage
    o.append(f'<rect x="{cx0}" y="{cage_top}" width="{cx1-cx0}" height="{cage_h}" rx="5" fill="#e8f1fc" stroke="{BLUE}" stroke-width="2.5"/>')
    o.append(text((cx0 + cx1) / 2, cage_top + 22, "Load", 12, BLUE, "middle", 600))
    o.append(text((cx0 + cx1) / 2, cage_top + 40, kg(W), 12, INK, "middle", 700))
    # acceleration
    o.append(arrow(296, cage_top + cage_h, 296, cage_top - 4, AQUA))
    o.append(text(314, cage_top + 30, f"a = {a:.2f} m/s²", 12, INK))
    # rope label
    ry = top + 40
    o.append(text(314, ry, f"Rope {res['rope']}", 12, MUTED))
    o.append(text(314, ry + 16, f"d = {d_mm:.0f} mm", 13, INK, weight=700))
    o.append(text(314, ry + 32, f"Wr = {kg(Wr)}", 12, INK))
    # length dimension
    dx = 410
    o.append(f'<line x1="{dx}" y1="{top}" x2="{dx}" y2="{cage_top}" stroke="{INK}" stroke-width="1.3" '
             f'marker-start="url(#tI)" marker-end="url(#tI2)"/>')
    o.append(f'<line x1="{dx-8}" y1="{top}" x2="{dx+8}" y2="{top}" stroke="{INK}" stroke-width="1.3"/>')
    o.append(f'<line x1="{dx-8}" y1="{cage_top}" x2="{dx+8}" y2="{cage_top}" stroke="{INK}" stroke-width="1.3"/>')
    my = (top + cage_top) / 2
    o.append(f'<rect x="{dx-42}" y="{my-12}" width="84" height="22" fill="#ffffff"/>')
    o.append(text(dx, my + 4, f"L = {L:g} m", 13, INK, "middle", 700))

    # ---------------- Right panel: free body diagram ----------------
    X0 = 470
    o.append(f'<line x1="{X0-15}" y1="20" x2="{X0-15}" y2="580" stroke="{LINE}" stroke-width="1.5"/>')
    o.append(text(X0 + 5, 28, "Free body diagram (rope + load)", 15, INK, weight=700))
    vals = [W, Wr, Facc, Fb, T]
    scale = 150 / max(vals)
    ln = lambda v: max(22, v * scale)

    bx, bw = 600, 90                     # body: load
    b_top, b_h = 330, 56
    cut_y = 175
    # rope segment + cut mark
    o.append(f'<line x1="{bx+bw/2}" y1="{cut_y}" x2="{bx+bw/2}" y2="{b_top}" stroke="#4b5563" stroke-width="3"/>')
    o.append(f'<path d="M{bx+bw/2-14},{cut_y} l7,-5 l7,10 l7,-10 l7,5" fill="none" stroke="{INK}" stroke-width="1.5"/>')
    o.append(f'<rect x="{bx}" y="{b_top}" width="{bw}" height="{b_h}" rx="5" fill="#e8f1fc" stroke="{BLUE}" stroke-width="2.5"/>')
    o.append(text(bx + bw / 2, b_top + 33, "Load", 12, BLUE, "middle", 600))
    # T up
    tx = bx + bw / 2
    o.append(arrow(tx, cut_y - 6, tx, cut_y - 6 - ln(T) * 0.55, INK))
    o.append(text(tx + 12, cut_y - 40, "T = W + Wr + Facc", 12, INK))
    o.append(text(tx + 12, cut_y - 24, kg(T), 13, INK, weight=700))
    # Wr at rope middle
    wy = (cut_y + b_top) / 2 - 10
    o.append(f'<circle cx="{tx}" cy="{wy}" r="4" fill="{BLUE}"/>')
    o.append(arrow(tx, wy, tx - 0.01, wy + ln(Wr) * 0.5, BLUE))
    o.append(text(tx - 12, wy + 10, "Wr (rope weight)", 12, INK, "end"))
    o.append(text(tx - 12, wy + 26, kg(Wr), 13, BLUE, "end", 700))
    # W down
    o.append(arrow(bx + 28, b_top + b_h, bx + 28, b_top + b_h + ln(W), BLUE))
    # Facc down (inertia)
    o.append(arrow(bx + bw - 22, b_top + b_h, bx + bw - 22, b_top + b_h + ln(Facc), AQUA, dash=True))
    o.append(text(bx + 16, b_top + b_h + ln(W) + 20, "W", 13, BLUE, "end", 700))
    o.append(text(bx + 16, b_top + b_h + ln(W) + 36, kg(W), 12, INK, "end"))
    o.append(text(bx + bw - 10, b_top + b_h + ln(Facc) + 20, "Facc = (W+Wr)·a/g", 12, INK))
    o.append(text(bx + bw - 10, b_top + b_h + ln(Facc) + 36, kg(Facc), 13, AQUA, weight=700))

    # Bending at sheave
    fx, fy = 820, 130
    o.append(f'<circle cx="{fx}" cy="{fy}" r="24" fill="#ffffff" stroke="{ORANGE}" stroke-width="3"/>')
    o.append(f'<path d="M{fx+24},{fy} l0,40" stroke="#4b5563" stroke-width="3"/>')
    o.append(arrow(fx + 24, fy + 46, fx + 24, fy + 46 + ln(Fb) * 0.6, ORANGE))
    o.append(text(fx, fy - 34, "At the sheave", 12, MUTED, "middle"))
    o.append(text(fx + 34, fy + 80, "Fb", 13, ORANGE, weight=700))
    o.append(text(fx - 4, fy + 46 + ln(Fb) * 0.6 + 20, "Fb = (Er·dw/D)·Ar", 12, INK, "middle"))
    o.append(text(fx - 4, fy + 46 + ln(Fb) * 0.6 + 36, kg(Fb), 13, ORANGE, "middle", 700))

    # Summary
    sy2 = 548
    o.append(f'<rect x="{X0}" y="{sy2-24}" width="420" height="52" rx="8" fill="#f4f6f9" stroke="{LINE}"/>')
    o.append(text(X0 + 12, sy2 - 4, f"Feq = Fa + Fb + Facc = {fin['Fa']:,.0f} + {Fb:,.0f} + {Facc:,.0f} = {kg(fin['Feq'])}", 12.5, INK, weight=600))
    o.append(text(X0 + 12, sy2 + 15, f"K = Fu / Feq = {fin['Fu']:,.0f} / {fin['Feq']:,.0f} = {fin['K']:.2f}", 12.5, INK, weight=600))

    defs = "".join(
        f'<marker id="{i}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
        for i, c in [("aB", BLUE), ("aO", ORANGE), ("aA", AQUA), ("aI", INK)])
    defs += (f'<marker id="tI" viewBox="0 0 10 10" refX="2" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
             f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>'
             f'<marker id="tI2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
             f'<path d="M0,0 L10,5 L0,10 z" fill="{INK}"/></marker>')
    return (f'<svg viewBox="0 0 900 590" xmlns="http://www.w3.org/2000/svg" '
            f'style="width:100%;height:auto;font-family:system-ui,-apple-system,Segoe UI,sans-serif;'
            f'background:#ffffff;border:1px solid {LINE};border-radius:12px">'
            f'<defs>{defs}</defs>{"".join(o)}</svg>')


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
st.title("Wire Rope Selector")
st.caption("Vertical hoist · Chapter 2: Wire Rope")

with st.sidebar:
    st.header("Inputs")
    app = st.selectbox("Application", list(APPLICATIONS.keys()))
    W = st.number_input("Load to be lifted, W (kg)", min_value=1.0, value=5500.0, step=100.0, format="%.0f")
    floors = None
    if app == "Elevator":
        floors = st.number_input("Number of floors", min_value=1, value=10, step=1)
        floor_h = st.number_input("Floor height (m)", min_value=2.0, value=3.0, step=0.1)
        L = floors * floor_h
        length_label = "L"
        st.caption(f"Rope length L = {floors} × {floor_h:g} = {L:g} m")
    else:
        L = st.number_input("Depth / lift height, L (m)", min_value=1.0, value=300.0, step=10.0, format="%.0f")
        length_label = "L_r"
    V = st.number_input("Rope speed, V (m/min)", min_value=1.0, value=500.0, step=10.0, format="%.0f")
    t = st.number_input("Time to reach speed, t (s)", min_value=0.1, value=10.0, step=1.0, format="%.1f")
    st.divider()
    st.caption(f"Fixed: n = {N_FACTOR}, k = {K_REQ}, g = {G} m/s², D ≤ {D_MAX_RATIO}d")

a = round(V / 60 / t, 2)
results = [r for r in (design(rope, W, L, a) for rope in APPLICATIONS[app]) if r]
if not results:
    st.markdown(f'<div class="verdict no">✖ Design is not safe: no {" / ".join(APPLICATIONS[app])} '
                f'rope reaches K = {K_REQ} over L = {L:g} m within D ≤ {D_MAX_RATIO}d.</div>',
                unsafe_allow_html=True)
    st.stop()
best = min(results, key=lambda r: (r["d"], r["D"]))
ok = best["final"]["K"] >= K_REQ

# 1. Decision
st.subheader("1. Decision")
c1, c2, c3, c4 = st.columns(4)
card(c1, "Selected rope", best["rope"], ROPES[best["rope"]]["nature"])
card(c2, "Rope diameter, d", f"{best['d'] * 10:.0f} mm", f"Wd = {best['Wd']:,.0f} kg")
card(c3, "Sheave diameter, D", f"{best['D']:.0f} cm",
     f"enlarged from {best['D_min']:.0f} cm" if best["adjusted"] else "table minimum")
card(c4, "Factor of safety, K", f"{best['final']['K']:.2f}", f"required ≥ {K_REQ}")
if ok:
    st.markdown(f'<div class="verdict ok">✔ Design is safe: {best["rope"]} wire rope, '
                f'd = {best["d"] * 10:.0f} mm, sheave D = {best["D"]:.0f} cm.</div>',
                unsafe_allow_html=True)
else:
    st.markdown('<div class="verdict no">✖ Design is not safe.</div>', unsafe_allow_html=True)

# 2. Diagram
st.subheader("2. System and free body diagram")
st.markdown(diagram_svg(app, best, W, L, a, floors if app == "Elevator" else None), unsafe_allow_html=True)

# 3. Effect
st.subheader("3. Effect of the sheave diameter")
g1, g2 = st.columns([3, 2])
with g1:
    st.markdown("**Factor of safety vs sheave diameter**")
    st.altair_chart(chart_k_vs_D(results), width="stretch")
with g2:
    st.markdown(f"**Loads on the rope ({best['rope']})**")
    st.altair_chart(chart_loads(best), width="stretch")
    if best["adjusted"]:
        drop = best["first"]["Fb"] - best["final"]["Fb"]
        st.caption(f"Enlarging D from {best['D_min']:.0f} to {best['D']:.0f} cm cuts the bending load "
                   f"by {drop:,.0f} kg, which raises K from {best['first']['K']:.2f} "
                   f"to {best['final']['K']:.2f}.")

# 4. Details
st.subheader("4. Details")
tab1, tab2, tab3 = st.tabs(["Solution steps", "Rope type selection", "Sheave grooves"])
with tab1:
    names = [r["rope"] for r in results]
    shown = st.selectbox("Show solution for", names, index=names.index(best["rope"]))
    show_solution(next(r for r in results if r["rope"] == shown), W, L, V, t, a, length_label)
with tab2:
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
    st.caption("Selection rule: the rope type with the smallest diameter that reaches the required K.")
with tab3:
    source, dims = groove_dims(best["d"] * 10)
    st.caption(f"{source} · d = {best['d'] * 10:.0f} mm")
    st.dataframe(pd.DataFrame([dims]), hide_index=True, width="stretch")
