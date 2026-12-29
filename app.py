import json
from pathlib import Path

import folium
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from shapely.geometry import shape
from streamlit_folium import st_folium

ROOT = Path(__file__).parent
DATA = ROOT / "data"
EXCEL = DATA / "Data_Dashboard_Kependudukan_Jakarta_Pusat.xlsx"
GEOJSON = DATA / "GEOJSONJAKPUS.geojson"
LOGO = ROOT / "assets" / "Logo_Jakarta_Pusat.png"

st.set_page_config(
    page_title="Dashboard Kependudukan Jakarta Pusat 2024",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_data
def load_data():
    kec = pd.read_excel(EXCEL, sheet_name="Kecamatan_2024")
    umur = pd.read_excel(EXCEL, sheet_name="Umur_JenisKelamin_2024")
    with open(GEOJSON, encoding="utf-8") as f:
        geo = json.load(f)

    # Standardize join key; NAMOBJ is the kecamatan name in the uploaded GeoJSON.
    kec["join_key"] = kec["Kecamatan"].astype(str).str.strip().str.casefold()
    for feature in geo["features"]:
        props = feature.setdefault("properties", {})
        props["join_key"] = str(props.get("NAMOBJ", "")).strip().casefold()

    lookup = kec.set_index("join_key").to_dict("index")
    matched = set()
    for feature in geo["features"]:
        key = feature["properties"]["join_key"]
        if key in lookup:
            feature["properties"].update(lookup[key])
            matched.add(key)

    missing = sorted(set(kec["join_key"]) - matched)
    if missing:
        raise ValueError("Nama kecamatan tidak cocok antara Excel dan GeoJSON: " + ", ".join(missing))

    return kec, umur, geo

try:
    kec, umur, geo = load_data()
except Exception as exc:
    st.error(f"Gagal membaca data: {exc}")
    st.stop()

total_penduduk = int(kec["Jumlah_Penduduk_2024"].sum())
total_laki = int(kec["Laki_laki_2024"].sum())
total_perempuan = int(kec["Perempuan_2024"].sum())
kepadatan_rata = total_penduduk / float(kec["Luas_km2_2024"].sum())

st.title("Dashboard Kependudukan Kota Administrasi Jakarta Pusat")
st.caption("Tahun data: 2024 | Sumber: BPS Kota Jakarta Pusat, Kota Jakarta Pusat Dalam Angka 2025")
st.markdown(
    "Dashboard interaktif untuk melihat jumlah penduduk, komposisi jenis kelamin, "
    "kepadatan penduduk, persebaran antarkecamatan, dan struktur umur."
)

with st.sidebar:
    if LOGO.exists():
        st.image(str(LOGO), use_container_width=True)
    st.header("Pengaturan tampilan")
    selected = st.multiselect(
        "Pilih kecamatan",
        options=kec["Kecamatan"].tolist(),
        default=kec["Kecamatan"].tolist(),
    )
    st.caption("Kosongkan pilihan untuk melihat seluruh kecamatan.")
    st.divider()
    st.caption("Satuan kepadatan: jiwa/km²")

if not selected:
    selected = kec["Kecamatan"].tolist()

view = kec[kec["Kecamatan"].isin(selected)].copy()
total_view = int(view["Jumlah_Penduduk_2024"].sum())
male_view = int(view["Laki_laki_2024"].sum())
female_view = int(view["Perempuan_2024"].sum())
area_view = float(view["Luas_km2_2024"].sum())
density_view = total_view / area_view if area_view else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Jumlah penduduk", f"{total_view:,.0f}".replace(",", "."))
c2.metric("Laki-laki", f"{male_view:,.0f}".replace(",", "."))
c3.metric("Perempuan", f"{female_view:,.0f}".replace(",", "."))
c4.metric("Kepadatan rata-rata", f"{density_view:,.0f} jiwa/km²".replace(",", "."))

tab1, tab2, tab3, tab4 = st.tabs(
    ["Ringkasan", "Peta choropleth", "Peta bubble", "Struktur umur"]
)

with tab1:
    left, right = st.columns([1.35, 1])
    with left:
        bar = px.bar(
            view.sort_values("Jumlah_Penduduk_2024", ascending=True),
            x="Jumlah_Penduduk_2024", y="Kecamatan", orientation="h",
            title="Jumlah penduduk menurut kecamatan",
            labels={"Jumlah_Penduduk_2024": "Jumlah penduduk (jiwa)", "Kecamatan": ""},
            text="Jumlah_Penduduk_2024",
        )
        bar.update_traces(texttemplate="%{text:,.0f}", textposition="outside", cliponaxis=False)
        bar.update_layout(height=440, margin=dict(l=10, r=35, t=55, b=30))
        st.plotly_chart(bar, use_container_width=True)
    with right:
        pie = px.pie(
            view, names="Kecamatan", values="Jumlah_Penduduk_2024",
            title="Persentase penduduk menurut kecamatan", hole=0.42,
        )
        pie.update_traces(textposition="inside", textinfo="percent")
        pie.update_layout(height=440, margin=dict(l=5, r=5, t=55, b=15))
        st.plotly_chart(pie, use_container_width=True)

    st.subheader("Tabel indikator kecamatan")
    display = view[[
        "Kecamatan", "Jumlah_Penduduk_2024", "Luas_km2_2024",
        "Kepadatan_jiwa_per_km2_2024", "Persentase_Penduduk_%",
        "Rasio_Jenis_Kelamin"
    ]].rename(columns={
        "Jumlah_Penduduk_2024": "Jumlah penduduk",
        "Luas_km2_2024": "Luas (km²)",
        "Kepadatan_jiwa_per_km2_2024": "Kepadatan (jiwa/km²)",
        "Persentase_Penduduk_%": "Penduduk (%)",
        "Rasio_Jenis_Kelamin": "Rasio jenis kelamin",
    })
    st.dataframe(display, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Kepadatan penduduk per kecamatan")
    st.caption("Warna polygon menunjukkan kepadatan penduduk (jiwa/km²). Klik wilayah untuk melihat atributnya.")
    vals = view["Kepadatan_jiwa_per_km2_2024"].astype(float)
    vmin, vmax = float(kec["Kepadatan_jiwa_per_km2_2024"].min()), float(kec["Kepadatan_jiwa_per_km2_2024"].max())
    palette = ["#fff7bc", "#fec44f", "#fe9929", "#ec7014", "#cc4c02"]
    def color_for(value):
        if vmax == vmin:
            idx = 2
        else:
            idx = min(4, int((float(value) - vmin) / (vmax - vmin) * 5))
        return palette[idx]
    geo_filtered = {
        "type": "FeatureCollection",
        "features": [
            f for f in geo["features"]
            if f["properties"].get("Kecamatan") in selected
        ]
    }
    m = folium.Map(location=[-6.17, 106.84], zoom_start=12, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Sources: Esri, HERE, Garmin, Intermap, increment P Corp., GEBCO, USGS, FAO, NPS, NRCAN, GeoBase, IGN, Kadaster NL, Ordnance Survey, Esri Japan, METI, Esri China (Hong Kong), and the GIS User Community",
        name="Esri World Topographic Map",
        overlay=False,
        control=True,
    ).add_to(m)
    folium.GeoJson(
        geo_filtered,
        name="Kepadatan penduduk",
        style_function=lambda feature: {
            "fillColor": color_for(feature["properties"]["Kepadatan_jiwa_per_km2_2024"]),
            "color": "#333333", "weight": 1.2, "fillOpacity": 0.72,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=["NAMOBJ", "Jumlah_Penduduk_2024", "Kepadatan_jiwa_per_km2_2024"],
            aliases=["Kecamatan:", "Jumlah penduduk:", "Kepadatan (jiwa/km²):"],
            localize=True, sticky=True,
        ),
    ).add_to(m)
    legend = """
    <div style="position: fixed; bottom: 28px; left: 28px; z-index:9999;
    background:white; padding:10px 12px; border:1px solid #999; border-radius:5px;
    font-size:12px; color:#222;">
    <b>Kepadatan (jiwa/km²)</b><br>
    <span style="color:#fff7bc">■</span> Rendah &nbsp;
    <span style="color:#fec44f">■</span>
    <span style="color:#fe9929">■</span>
    <span style="color:#ec7014">■</span>
    <span style="color:#cc4c02">■</span> Tinggi
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend))
    st_folium(m, use_container_width=True, height=590, returned_objects=[])

with tab3:
    st.subheader("Jumlah penduduk per kecamatan")
    st.caption("Lingkaran ditempatkan pada titik representatif di dalam polygon kecamatan; ukuran lingkaran mengikuti jumlah penduduk.")
    m2 = folium.Map(location=[-6.17, 106.84], zoom_start=12, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles © Esri — Sources: Esri, HERE, Garmin, Intermap, increment P Corp., GEBCO, USGS, FAO, NPS, NRCAN, GeoBase, IGN, Kadaster NL, Ordnance Survey, Esri Japan, METI, Esri China (Hong Kong), and the GIS User Community",
        name="Esri World Topographic Map",
        overlay=False,
        control=True,
    ).add_to(m2)
    for feature in geo["features"]:
        props = feature["properties"]
        name = props.get("Kecamatan")
        if name not in selected:
            continue
        geom = shape(feature["geometry"])
        point = geom.representative_point()
        pop = float(props["Jumlah_Penduduk_2024"])
        radius = 5 + 18 * ((pop - float(kec["Jumlah_Penduduk_2024"].min())) /
                           (float(kec["Jumlah_Penduduk_2024"].max()) - float(kec["Jumlah_Penduduk_2024"].min())))
        folium.CircleMarker(
            location=[point.y, point.x],
            radius=radius,
            color="#174a7e",
            weight=1.5,
            fill=True,
            fill_color="#3182bd",
            fill_opacity=0.62,
            tooltip=(
                f"<b>{name}</b><br>"
                f"Jumlah penduduk: {pop:,.0f} jiwa<br>"
                f"Kepadatan: {props['Kepadatan_jiwa_per_km2_2024']:,.0f} jiwa/km²"
            ),
        ).add_to(m2)
        folium.GeoJson(
            feature,
            style_function=lambda x: {"fillOpacity": 0, "color": "#777", "weight": 0.7},
            tooltip=folium.GeoJsonTooltip(fields=["NAMOBJ"], aliases=["Kecamatan:"]),
        ).add_to(m2)
    st_folium(m2, use_container_width=True, height=590, returned_objects=[])

with tab4:
    st.subheader("Piramida penduduk Jakarta Pusat menurut kelompok umur")
    age = umur.copy()
    age["Kelompok_Umur"] = age["Kelompok_Umur"].astype(str)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=age["Kelompok_Umur"], x=age["Laki_laki_minus"], name="Laki-laki",
        orientation="h", marker_color="#3977a8",
        hovertemplate="Kelompok umur: %{y}<br>Laki-laki: %{customdata:,.0f}<extra></extra>",
        customdata=age["Laki_laki_2024"],
    ))
    fig.add_trace(go.Bar(
        y=age["Kelompok_Umur"], x=age["Perempuan_2024"], name="Perempuan",
        orientation="h", marker_color="#d9799b",
        hovertemplate="Kelompok umur: %{y}<br>Perempuan: %{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="relative", height=650,
        title="Struktur umur dan jenis kelamin",
        xaxis_title="Jumlah penduduk (jiwa; laki-laki ditampilkan negatif)",
        yaxis_title="Kelompok umur",
        legend_title="Jenis kelamin",
        margin=dict(l=20, r=20, t=60, b=50),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.info("Data kelompok umur merupakan total tingkat Kota Jakarta Pusat, bukan data per kecamatan.")

with st.expander("Sumber data dan catatan metodologis"):
    st.markdown(
        "- Sumber statistik: BPS Kota Jakarta Pusat, *Kota Jakarta Pusat Dalam Angka 2025*, data tahun 2024; "
        "data penduduk bersumber dari Dinas Kependudukan dan Pencatatan Sipil DKI Jakarta.\n"
        "- Data luas wilayah: Bagian Tata Pemerintahan Kota Jakarta Pusat, sebagaimana dicantumkan dalam file sumber.\n"
        "- Batas administrasi berasal dari GeoJSON yang diunggah pengguna. Kesesuaian dan status legal batas perlu diverifikasi terhadap metadata penerbit.\n"
        "- Kelompok umur merupakan agregat tingkat kota dan tidak boleh ditafsirkan sebagai distribusi per kecamatan."
    )
