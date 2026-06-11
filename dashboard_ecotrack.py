import os
import sqlite3
from io import BytesIO
from datetime import datetime

import pandas as pd
import streamlit as st
import plotly.express as px


st.set_page_config(
    page_title="EcoTrack 2.0",
    page_icon="🌿",
    layout="wide"
)

try:
    from streamlit_autorefresh import st_autorefresh
    AUTO_REFRESH_OK = True
except:
    AUTO_REFRESH_OK = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    PDF_OK = True
except:
    PDF_OK = False


st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #06140c, #0e1117);
}
.main-title {
    font-size: 46px;
    font-weight: 900;
    color: #7CFC00;
}
.subtitle {
    font-size: 18px;
    color: #d7ffd7;
}
.card {
    background-color: #161b22;
    padding: 20px;
    border-radius: 16px;
    border-left: 6px solid #7CFC00;
    margin-bottom: 15px;
}
.alert-card {
    background-color: #3b1111;
    padding: 18px;
    border-radius: 14px;
    border-left: 6px solid #ff3333;
    margin-bottom: 15px;
}
.good-card {
    background-color: #10291a;
    padding: 18px;
    border-radius: 14px;
    border-left: 6px solid #00cc66;
    margin-bottom: 15px;
}
</style>
""", unsafe_allow_html=True)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CAMINHO_BANCO = os.path.join(BASE_DIR, "ecotrack.db")


@st.cache_data(ttl=5)
def carregar_dados():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    df = pd.read_sql_query("SELECT * FROM registros ORDER BY id DESC", conexao)
    conexao.close()
    return df


def gerar_pdf(df, total_registros, total_animais, total_especies, total_alertas):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)

    largura, altura = A4

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, altura - 50, "Relatório EcoTrack / WildVision IoT")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, altura - 80, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, altura - 120, "Resumo Geral")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, altura - 145, f"Total de registros: {total_registros}")
    pdf.drawString(50, altura - 165, f"Animais estimados: {total_animais}")
    pdf.drawString(50, altura - 185, f"Espécies detectadas: {total_especies}")
    pdf.drawString(50, altura - 205, f"Alertas de espécies raras: {total_alertas}")

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, altura - 245, "Top espécies detectadas")

    y = altura - 270
    ranking = df["especie"].value_counts().head(10)

    pdf.setFont("Helvetica", 10)
    for especie, qtd in ranking.items():
        pdf.drawString(50, y, f"{especie}: {qtd} registro(s)")
        y -= 18

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y - 20, "Análise automática")

    y -= 45
    pdf.setFont("Helvetica", 10)

    texto = [
        "O sistema identificou movimentação relevante da fauna no período analisado.",
        "Áreas com maior concentração de registros devem receber atenção no monitoramento.",
        "Alertas de espécies raras indicam necessidade de acompanhamento ambiental reforçado.",
        "Os dados podem ser usados para estudos ecológicos, relatórios acadêmicos e tomada de decisão."
    ]

    for linha in texto:
        pdf.drawString(50, y, linha)
        y -= 16

    pdf.save()
    buffer.seek(0)
    return buffer


if not os.path.exists(CAMINHO_BANCO):
    st.error("Banco ecotrack.db não encontrado na pasta do projeto.")
    st.stop()

try:
    df = carregar_dados()
except Exception as erro:
    st.error(f"Erro ao abrir o banco de dados: {erro}")
    st.stop()

if df.empty:
    st.warning("Nenhum registro encontrado ainda.")
    st.stop()

df["data_hora"] = pd.to_datetime(df["data_hora"], errors="coerce")

if "quantidade" not in df.columns:
    df["quantidade"] = 1

if "especie" not in df.columns:
    df["especie"] = "Não informado"

if "local" not in df.columns:
    if "localizacao" in df.columns:
        df["local"] = df["localizacao"]
    else:
        df["local"] = "Não informado"

if "alerta" not in df.columns:
    df["alerta"] = "NORMAL"


st.sidebar.title("🌿 EcoTrack 2.0")
pagina = st.sidebar.radio(
    "Menu",
    [
        "🏠 Início",
        "📊 Dashboard",
        "🌎 Mapa",
        "🚨 Alertas",
        "📷 Galeria",
        "📋 Dados",
        "📄 Relatório PDF",
        "🤖 Análise IA"
    ]
)

st.sidebar.divider()
st.sidebar.subheader("⚙️ Sistema")

auto_refresh = st.sidebar.checkbox("Atualização automática", value=False)

if auto_refresh:
    if AUTO_REFRESH_OK:
        st_autorefresh(interval=5000, key="refresh")
        st.sidebar.success("Atualizando a cada 5 segundos")
    else:
        st.sidebar.warning("Instale: pip install streamlit-autorefresh")

if st.sidebar.button("🔄 Atualizar agora"):
    st.cache_data.clear()
    st.rerun()


st.sidebar.divider()
st.sidebar.subheader("🔍 Filtros")

especies = sorted(df["especie"].dropna().unique())
locais = sorted(df["local"].dropna().unique())

filtro_especie = st.sidebar.multiselect("Espécie", especies, default=especies)
filtro_local = st.sidebar.multiselect("Local", locais, default=locais)

datas_validas = df["data_hora"].dropna()

if not datas_validas.empty:
    data_min = datas_validas.min().date()
    data_max = datas_validas.max().date()

    intervalo = st.sidebar.date_input(
        "Período",
        value=(data_min, data_max),
        min_value=data_min,
        max_value=data_max
    )
else:
    intervalo = None

busca = st.sidebar.text_input("Buscar por espécie/local")

df_filtrado = df[
    df["especie"].isin(filtro_especie) &
    df["local"].isin(filtro_local)
]

if intervalo and len(intervalo) == 2:
    inicio, fim = intervalo
    df_filtrado = df_filtrado[
        (df_filtrado["data_hora"].dt.date >= inicio) &
        (df_filtrado["data_hora"].dt.date <= fim)
    ]

if busca:
    busca = busca.lower()
    df_filtrado = df_filtrado[
        df_filtrado["especie"].astype(str).str.lower().str.contains(busca) |
        df_filtrado["local"].astype(str).str.lower().str.contains(busca)
    ]

total_registros = len(df_filtrado)
total_animais = int(df_filtrado["quantidade"].sum())
total_especies = df_filtrado["especie"].nunique()
total_alertas = len(df_filtrado[df_filtrado["alerta"] == "ESPECIE RARA"])


def mostrar_kpis():
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📌 Registros", total_registros)
    col2.metric("🐾 Animais estimados", total_animais)
    col3.metric("🦜 Espécies", total_especies)
    col4.metric("🚨 Alertas", total_alertas)


if pagina == "🏠 Início":
    st.markdown('<div class="main-title">🌿 EcoTrack / WildVision IoT 2.0</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="subtitle">Monitoramento ambiental inteligente com visão computacional, IoT, banco de dados e análise automática.</div>',
        unsafe_allow_html=True
    )

    st.divider()
    mostrar_kpis()

    st.markdown("""
    <div class="card">
        <h3>Sobre o sistema</h3>
        <p>
        O EcoTrack / WildVision IoT é um sistema inteligente para monitoramento de fauna.
        Ele utiliza câmera, inteligência artificial e banco de dados para registrar animais,
        identificar espécies, gerar alertas e visualizar dados em um dashboard profissional.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    ### Recursos da versão 2.0

    - Dashboard profissional
    - Atualização automática
    - Filtros por espécie, local e data
    - Busca inteligente
    - Ranking de espécies
    - Linha do tempo das detecções
    - Mapa das ocorrências
    - Central de alertas
    - Galeria de capturas
    - Exportação CSV
    - Relatório PDF
    - Análise automática estilo IA
    """)

elif pagina == "📊 Dashboard":
    st.title("📊 Dashboard Geral")
    mostrar_kpis()
    st.divider()

    if df_filtrado.empty:
        st.warning("Nenhum dado encontrado com os filtros selecionados.")
        st.stop()

    col1, col2 = st.columns(2)

    especies_df = df_filtrado.groupby("especie")["quantidade"].sum().reset_index()

    fig_pizza = px.pie(
        especies_df,
        names="especie",
        values="quantidade",
        title="Distribuição estimada por espécie",
        hole=0.35
    )
    col1.plotly_chart(fig_pizza, use_container_width=True)

    ranking = df_filtrado["especie"].value_counts().reset_index()
    ranking.columns = ["Espécie", "Registros"]

    fig_barra = px.bar(
        ranking,
        x="Espécie",
        y="Registros",
        title="Ranking de espécies mais detectadas"
    )
    col2.plotly_chart(fig_barra, use_container_width=True)

    if not df_filtrado["data_hora"].dropna().empty:
        linha = df_filtrado.groupby(df_filtrado["data_hora"].dt.date)["quantidade"].sum().reset_index()
        linha.columns = ["Data", "Quantidade"]

        fig_linha = px.line(
            linha,
            x="Data",
            y="Quantidade",
            markers=True,
            title="Linha do tempo das detecções"
        )
        st.plotly_chart(fig_linha, use_container_width=True)

    if "confianca" in df_filtrado.columns:
        fig_conf = px.box(
            df_filtrado,
            x="especie",
            y="confianca",
            title="Distribuição da confiança da IA por espécie"
        )
        st.plotly_chart(fig_conf, use_container_width=True)

elif pagina == "🌎 Mapa":
    st.title("🌎 Mapa das Detecções")

    if "latitude" in df_filtrado.columns and "longitude" in df_filtrado.columns:
        mapa = df_filtrado.dropna(subset=["latitude", "longitude"])

        if mapa.empty:
            st.warning("Os registros ainda não possuem latitude e longitude.")
        else:
            st.map(mapa, latitude="latitude", longitude="longitude")

            st.dataframe(
                mapa[["especie", "quantidade", "local", "data_hora", "latitude", "longitude"]],
                use_container_width=True
            )
    else:
        st.warning("As colunas latitude e longitude ainda não existem no banco.")

elif pagina == "🚨 Alertas":
    st.title("🚨 Central de Alertas")

    alertas = df_filtrado[df_filtrado["alerta"] == "ESPECIE RARA"]

    if alertas.empty:
        st.markdown("""
        <div class="good-card">
            <h3>✅ Nenhum alerta crítico</h3>
            <p>Não há registros de espécies raras no filtro atual.</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        for _, linha in alertas.iterrows():
            st.markdown(f"""
            <div class="alert-card">
                <h3>🚨 Espécie rara detectada</h3>
                <p><b>Espécie:</b> {linha.get("especie", "Não informado")}</p>
                <p><b>Quantidade:</b> {linha.get("quantidade", "Não informado")}</p>
                <p><b>Local:</b> {linha.get("local", "Não informado")}</p>
                <p><b>Data/Hora:</b> {linha.get("data_hora", "Não informado")}</p>
                <p><b>Confiança:</b> {linha.get("confianca", "Não informado")}%</p>
            </div>
            """, unsafe_allow_html=True)

elif pagina == "📷 Galeria":
    st.title("📷 Galeria de Capturas")

    if "imagem" not in df_filtrado.columns:
        st.info("A coluna imagem não existe no banco.")
    else:
        imagens = df_filtrado.dropna(subset=["imagem"])

        if imagens.empty:
            st.warning("Nenhuma imagem encontrada.")
        else:
            colunas = st.columns(3)
            i = 0

            for _, linha in imagens.iterrows():
                caminho = linha["imagem"]

                if not os.path.isabs(caminho):
                    caminho = os.path.join(BASE_DIR, caminho)

                if os.path.exists(caminho):
                    with colunas[i % 3]:
                        st.image(
                            caminho,
                            caption=f'{linha.get("especie", "Animal")} | {linha.get("local", "")}',
                            use_container_width=True
                        )
                    i += 1

elif pagina == "📋 Dados":
    st.title("📋 Base de Registros")
    st.dataframe(df_filtrado, use_container_width=True)

    csv = df_filtrado.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Baixar CSV",
        csv,
        "registros_ecotrack.csv",
        "text/csv"
    )

elif pagina == "📄 Relatório PDF":
    st.title("📄 Relatório do Monitoramento")

    mostrar_kpis()

    st.markdown("""
    Este relatório resume os registros filtrados no dashboard.
    Ele pode ser usado em apresentação, documentação acadêmica ou entrega do projeto.
    """)

    if PDF_OK:
        pdf = gerar_pdf(
            df_filtrado,
            total_registros,
            total_animais,
            total_especies,
            total_alertas
        )

        st.download_button(
            "⬇️ Baixar relatório PDF",
            data=pdf,
            file_name="relatorio_ecotrack.pdf",
            mime="application/pdf"
        )
    else:
        st.warning("Para gerar PDF, instale: pip install reportlab")

elif pagina == "🤖 Análise IA":
    st.title("🤖 Análise Inteligente")

    mostrar_kpis()
    st.divider()

    if df_filtrado.empty:
        st.warning("Nenhum dado disponível para análise.")
        st.stop()

    especie_top = df_filtrado["especie"].value_counts().idxmax()
    local_top = df_filtrado["local"].value_counts().idxmax()

    media_confianca = 0
    if "confianca" in df_filtrado.columns:
        media_confianca = df_filtrado["confianca"].mean()

    st.markdown(f"""
    <div class="card">
        <h3>Relatório automático</h3>
        <p>Foram analisados <b>{total_registros}</b> registros.</p>
        <p>A espécie mais detectada foi <b>{especie_top}</b>.</p>
        <p>O local com maior concentração de registros foi <b>{local_top}</b>.</p>
        <p>Foram identificados <b>{total_alertas}</b> alerta(s) de espécie rara.</p>
        <p>A confiança média das detecções foi de <b>{media_confianca:.1f}%</b>.</p>
    </div>
    """, unsafe_allow_html=True)

    if total_alertas > 0:
        st.markdown("""
        <div class="alert-card">
            <h3>Recomendação crítica</h3>
            <p>
            Existem registros de espécies raras. Recomenda-se reforçar o monitoramento,
            salvar evidências e verificar a região com maior concentração de alertas.
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="good-card">
            <h3>Situação estável</h3>
            <p>
            Não foram identificados alertas críticos no período selecionado.
            O sistema indica monitoramento normal.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    ### Recomendações

    - Manter a câmera ativa nas áreas de maior movimentação.
    - Exportar relatórios periodicamente.
    - Priorizar análise de espécies raras.
    - Comparar os dados por dia para identificar aumento ou redução populacional.
    - Utilizar o projeto como exemplo de IoT + IA + banco de dados + dashboard.
    """)

st.divider()
st.caption("EcoTrack / WildVision IoT 2.0 — Sistema inteligente de monitoramento ambiental.")