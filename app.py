import base64
from pathlib import Path
from urllib.parse import quote

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from PIL import Image
from pyproj import Transformer
from scipy.spatial import Delaunay, cKDTree
from streamlit_folium import st_folium

Image.MAX_IMAGE_PIXELS = None
BASE_DIR = Path(__file__).resolve().parent
ICON = BASE_DIR / "assets" / "icon.png"
st.set_page_config(page_title="Vectoria | Salma Ibrahim",
                   page_icon=str(ICON) if ICON.exists() else "🛰️", layout="wide")
ASSETS_DIR = BASE_DIR / "assets"
TOOLBOX_DIR = BASE_DIR / "toolbox"

APP_URL = "https://vectoria--gis.streamlit.app"
GITHUB = "https://github.com/shammad230-byte/vectoria_GIS"
LINKEDIN = ""  # حطي رابط حسابك هنا
EMAIL = ""     # حطي إيميلك هنا

# (title_en, title_ar, stack, summary_en, summary_ar, details_en, details_ar)
PROJECTS = [
    ("Multi-Map Physical Atlas of Egypt", "أطلس مصر الطبيعية متعدد الخرائط",
     "ArcGIS Pro • DEM • Cartography",
     "Topography, geology, soil, rainfall, temperature and pressure layouts.",
     "خرائط الطبوغرافيا، الجيولوجيا، التربة، الأمطار، الحرارة، والضغط الجوي.",
     "Full cartographic layouts covering DEM clipping, hillshade, aspect, geomorphology and climate surfaces.",
     "إخراج خرائطي متكامل يشمل قص DEM، الظلال التضاريسية، الاتجاه، الجيومورفولوجيا، وتوزيعات المناخ."),
    ("ArcPy Toolbox & Geodatabase Automation", "صندوق أدوات ArcPy وأتمتة قواعد البيانات",
     "Python • arcpy • OOP • .pyt",
     "Custom geoprocessing tools, domains and structured spatial editing.",
     "أدوات معالجة مخصصة، نطاقات سمات، ومسارات تحرير مكانية منظمة.",
     "Custom .pyt toolbox automating geodatabase creation, schema checks and repeatable spatial edits.",
     "صندوق أدوات .pyt لأتمتة إنشاء قواعد البيانات الجغرافية وفحص البنية وتنفيذ التعديلات المكانية."),
    ("Satellite Imagery & Change Monitoring", "تحليل المرئيات الفضائية وتتبع التغير",
     "ENVI • Imagery • Plotly",
     "Mosaicking, spectral subsetting, supervised classification and trend reports.",
     "موزاييك المرئيات، الاقتطاع الطيفي، التصنيف الموجّه، وتقارير الاتجاه.",
     "ENVI mosaic workflows, spectral subsetting, supervised classification and Plotly summaries.",
     "موزاييك في ENVI، اقتطاع طيفي، تصنيف موجّه، وتقارير تفاعلية عبر Plotly."),
]

# (file stem, title_en, title_ar)
ATLAS = [
    ("Topographic", "Topographic map", "الخريطة الطبوغرافية"),
    ("Geological_formations", "Geological formations", "التكوينات الجيولوجية"),
    ("soil type", "Soil types", "أنواع التربة"),
    ("rain", "Rainfall", "توزيع الأمطار"),
    ("Tempreture", "Temperature", "خريطة الحرارة"),
    ("Pressure", "Atmospheric pressure", "الضغط الجوي"),
]

CRS = {"WGS84 (Lat/Lon)": 4326, "UTM 35N": 32635, "UTM 36N": 32636, "Egypt Red Belt": 22992}

with st.sidebar:
    lang = st.radio("Language / اللغة", ["العربية", "English"], horizontal=True, key="lang")
    is_ar = lang == "العربية"

    def t(ar, en):
        return ar if is_ar else en

    mode = st.radio(
        t("الوضع", "Mode"), ["simple", "advanced"], key="mode",
        format_func=lambda m: t("العرض", "Showcase") if m == "simple" else t("المعمل", "Spatial lab"),
    )
    st.divider()
    links = [f"[GitHub]({GITHUB})"]
    if LINKEDIN:
        links.append(f"[LinkedIn]({LINKEDIN})")
    if EMAIL:
        links.append(f"[Email](mailto:{EMAIL})")
    st.markdown(" • ".join(links))
    st.link_button(t("شارك على واتساب", "Share on WhatsApp"),
                   f"https://wa.me/?text={quote(APP_URL)}")
    st.link_button(t("شارك على LinkedIn", "Share on LinkedIn"),
                   f"https://www.linkedin.com/sharing/share-offsite/?url={quote(APP_URL, safe='')}")

direction = "rtl" if is_ar else "ltr"

# خطوط كونتور للخلفية
waves = "".join(
    f"<path d='M0 {y} C 200 {y-45}, 380 {y+40}, 600 {y} S 1000 {y-35}, 1200 {y}'/>"
    for y in range(40, 600, 55))
svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='1200' height='600'>"
       f"<g fill='none' stroke='#8a6d3b' stroke-opacity='0.16'>{waves}</g></svg>")
WAVES = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
logo = (f'<img src="data:image/png;base64,{base64.b64encode(ICON.read_bytes()).decode()}" '
        'width="48" style="vertical-align:middle; margin-inline-end:10px">') if ICON.exists() else ""
st.markdown(f"""
<style>
.stApp {{background: url("{WAVES}"), linear-gradient(160deg,#f7eedb 0%,#eadbb8 60%,#cfd3a8 100%); background-attachment:fixed;}}
header[data-testid="stHeader"] {{background:transparent;}}
.hero {{background: url("{WAVES}"), linear-gradient(120deg,#e4cf9f,#b9c48f);}}
section[data-testid="stSidebar"] {{background:#e3d5b3;}}
.block-container {{max-width:1200px; padding-top:3rem;}}
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] {{direction:{direction}; text-align:start;}}
.card {{background:rgba(255,250,238,.85); border:1px solid rgba(47,93,67,.30); border-radius:14px; padding:18px 20px; margin-bottom:14px;}}
.tag {{color:#2f5d43; font-size:13px; direction:ltr; display:inline-block;}}
       .stApp {{background-image: url("{WAVES}"), linear-gradient(135deg,#f6e2b3 0%,#efc9a0 30%,#c9d6a3 65%,#9fc9b8 100%);}}
section[data-testid="stSidebar"] {{background: linear-gradient(180deg,#f1dcae,#b8cfae);}}
.card {{background: rgba(255,255,255,0.35); backdrop-filter: blur(8px); border:1px solid rgba(255,255,255,0.6);}}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="card hero">
<h1>{logo}Vectoria</h1>
<h2>{t("سلمى إبراهيم", "Salma Ibrahim")}</h2>
<p style="color:#2f5d43">{t("نظم المعلومات الجغرافية والاستشعار عن بعد والمساحة", "GIS, Remote Sensing & Surveying")}</p>
<p>{t("أحوّل البيانات المكانية والجدولية إلى خرائط ومؤشرات وتقارير واضحة.", "I turn spatial and tabular data into clear maps, indicators and reports.")}</p>
<p>{t("١. اختاري الوضع من القائمة الجانبية. ٢. استعرض المشاريع أو ارفع ملفك. ٣. شارك الرابط.", "1. Pick a mode in the sidebar. 2. Browse projects or upload a file. 3. Share the link.")}</p>
</div>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_map(path, max_width=1600):
    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((max_width, max_width * 3))
        return img


def showcase():
    for col, label, value in zip(
        st.columns(4),
        [t("مشاريع مختارة", "Featured projects"), t("الأتمتة", "Automation"), t("التصور", "Visuals"), t("التركيز", "Focus")],
        [len(PROJECTS), "ArcPy", "Plotly", "Spatial QA"],
    ):
        col.metric(label, value)

    st.subheader(t("المشاريع المختارة", "Featured projects"))
    for col, p in zip(st.columns(3), PROJECTS):
        col.markdown(f'<div class="card"><span class="tag">{p[2]}</span><h4>{t(p[1], p[0])}</h4>'
                     f'<p>{t(p[4], p[3])}</p></div>', unsafe_allow_html=True)
    i = st.selectbox(t("اختر مشروعًا لعرض التفاصيل", "Project details"), range(len(PROJECTS)),
                     format_func=lambda n: t(PROJECTS[n][1], PROJECTS[n][0]))
    st.write(t(PROJECTS[i][6], PROJECTS[i][5]))
    st.link_button(t("فتح على GitHub", "Open on GitHub"), GITHUB)

    st.subheader("ArcGIS Python Toolbox (.pyt)")
    tools = sorted(TOOLBOX_DIR.glob("*.pyt"))
    if tools:
        st.download_button(t("تحميل الأداة", "Download toolbox"), tools[0].read_bytes(), tools[0].name)
        with st.expander(t("عرض الكود", "View code")):
            st.code(tools[0].read_text(encoding="utf-8", errors="replace"), language="python")
    else:
        st.caption(t("الأداة غير متاحة حاليًا.", "The toolbox is not available yet."))

    st.subheader(t("أطلس مصر الطبيعية", "Physical atlas of Egypt"))
    cols = st.columns(3)
    for n, (stem, en, ar) in enumerate(ATLAS):
        path = next((ASSETS_DIR / f"{stem}{e}" for e in (".jpg", ".png")
                     if (ASSETS_DIR / f"{stem}{e}").exists()), None)
        with cols[n % 3]:
            if path:
                st.image(load_map(str(path)), caption=t(ar, en), use_container_width=True)
            else:
                st.info(t(f"{ar}: الصورة غير متاحة", f"{en}: image not available"))


def idw(lon, lat, vals, res, power, k):
    gx, gy = np.meshgrid(np.linspace(lon.min(), lon.max(), res), np.linspace(lat.min(), lat.max(), res))
    kx = np.cos(np.radians(lat.mean()))  # تصحيح مسافة خطوط الطول
    pts = np.column_stack([lon * kx, lat])
    query = np.column_stack([gx.ravel() * kx, gy.ravel()])
    d, idx = cKDTree(pts).query(query, k=list(range(1, min(k, len(pts)) + 1)))
    w = 1.0 / np.maximum(d, 1e-9) ** power
    z = (w * vals[idx]).sum(axis=1) / w.sum(axis=1)
    try:  # إخفاء المناطق خارج نطاق النقاط
        z[Delaunay(pts).find_simplex(query) < 0] = np.nan
    except Exception:
        pass  # النقاط على خط واحد
    return gx, gy, z.reshape(gx.shape)


def read_table(file):
    if file.name.lower().endswith(".xlsx"):
        return pd.read_excel(file)
    try:
        return pd.read_csv(file, encoding="utf-8-sig")
    except UnicodeDecodeError:
        file.seek(0)
        return pd.read_csv(file, encoding="cp1256")


def lab():
    st.subheader(t("معمل البيانات والخرائط", "Spatial data lab"))
    up = st.file_uploader(t("ارفع ملف CSV أو Excel", "Upload CSV or Excel"), type=["csv", "xlsx"])
    if up:
        try:
            df = read_table(up)
        except Exception as e:
            st.error(t("تعذرت قراءة الملف: ", "Could not read the file: ") + str(e))
            return
    else:
        rng = np.random.default_rng(42)
        la, lo = rng.uniform(23.5, 31.3, 180), rng.uniform(25.5, 34.2, 180)
        temp = 28.5 - 0.55 * (la - 23.5) + 0.15 * (lo - 30) + rng.normal(0, 0.4, 180)
        df = pd.DataFrame({"lat": la, "lon": lo, "temp_c": temp.round(2)})
        st.caption(t("بيانات حرارة تجريبية (ليست قياسات حقيقية).", "Synthetic temperature sample, not real measurements."))

    cols = df.columns.tolist()
    if len(cols) < 3:
        st.warning(t("الملف يحتاج ٣ أعمدة على الأقل.", "The file needs at least 3 columns."))
        return

    def guess(names, default):
        return next((i for i, c in enumerate(cols) if str(c).strip().lower() in names), default)

    c1, c2, c3, c4 = st.columns(4)
    y_col = c1.selectbox("Latitude / Y", cols, index=guess({"lat", "latitude", "y", "northing"}, 0))
    x_col = c2.selectbox("Longitude / X", cols, index=guess({"lon", "long", "lng", "longitude", "x", "easting"}, 1))
    others = [c for c in cols if c not in (x_col, y_col)]
    others.sort(key=lambda c: not pd.api.types.is_numeric_dtype(df[c]))
    v_col = c3.selectbox(t("عمود القيمة", "Value column"), others)
    crs = c4.selectbox(t("نظام الإحداثيات", "Coordinate system"), list(CRS))
    if x_col == y_col:
        st.warning(t("اختر عمودين مختلفين للإحداثيات.", "Pick two different coordinate columns."))
        return

    data = pd.DataFrame({
        "x": pd.to_numeric(df[x_col], errors="coerce"),
        "y": pd.to_numeric(df[y_col], errors="coerce"),
        "v": pd.to_numeric(df[v_col], errors="coerce"),
    }).replace([np.inf, -np.inf], np.nan).dropna()
    if CRS[crs] != 4326:
        tr = Transformer.from_crs(CRS[crs], 4326, always_xy=True)
        data["x"], data["y"] = tr.transform(data["x"].to_numpy(), data["y"].to_numpy())
    data = data[data.x.between(-180, 180) & data.y.between(-90, 90)]
    if len(data) < 3:
        st.warning(t("لا توجد ٣ نقاط صالحة. راجع الأعمدة ونظام الإحداثيات.",
                     "Fewer than 3 valid points. Check the columns and coordinate system."))
        return

    m = folium.Map(tiles="CartoDB positron")
    for r in data.head(1000).itertuples():
        folium.CircleMarker([r.y, r.x], radius=3, color="#2f5d43", fill=True,
                            popup=f"{v_col}: {r.v:.2f}").add_to(m)
    m.fit_bounds([[data.y.min(), data.x.min()], [data.y.max(), data.x.max()]])
    st_folium(m, use_container_width=True, height=420, returned_objects=[])

    p1, p2, p3, p4 = st.columns(4)
    res = p1.slider(t("دقة الشبكة", "Grid resolution"), 60, 220, 120, 20)
    power = p2.slider("IDW power (p)", 1.0, 4.0, 2.0, 0.25)
    k = p3.slider(t("عدد الجيران (k)", "Neighbors (k)"), 3, 20, 8)
    step = p4.number_input(t("فاصل الكونتور", "Contour interval"), min_value=0.1, value=1.0, step=0.5)

    gx, gy, z = idw(data.x.to_numpy(), data.y.to_numpy(), data.v.to_numpy(), res, power, k)
    low = np.floor(np.nanmin(z) / step) * step
    n = max(int(np.ceil((np.nanmax(z) - low) / step)), 1)
    if n > 40:
        levels = np.linspace(np.nanmin(z), np.nanmax(z), 21)
        st.info(t("الفاصل صغير جدًا، فتم استخدام ٢٠ مستوى.", "Interval too small, so 20 levels are used."))
    else:
        levels = low + step * np.arange(n + 1)

    fig, ax = plt.subplots(figsize=(10, 5))
    filled = ax.contourf(gx, gy, z, levels=levels, cmap="RdYlBu_r")
    lines = ax.contour(gx, gy, z, levels=levels, colors="#07131d", linewidths=0.6)
    ax.clabel(lines, fontsize=7, fmt="%.1f")
    ax.scatter(data.x, data.y, c="white", edgecolors="black", s=10)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect(1 / np.cos(np.radians(data.y.mean())))
    fig.colorbar(filled, ax=ax, label=str(v_col))
    st.pyplot(fig)
    plt.close(fig)

    hist = px.histogram(data, x="v", template="plotly_white", color_discrete_sequence=["#2f5d43"],
                        labels={"v": str(v_col)}, title=t("توزيع القيم", "Value distribution"))
    st.plotly_chart(hist, use_container_width=True)
    st.dataframe(df.head(15), use_container_width=True)


if mode == "simple":
    showcase()
else:
    lab()
