import streamlit as st
import datetime
import pandas as pd
import os

# Arquivos de dados
ARQUIVO = "academia_log.csv"
ARQUIVO_PESSOAS = "pessoas.csv"

# --- Funções auxiliares ---
def carregar_registros():
    if not os.path.exists(ARQUIVO):
        return pd.DataFrame(columns=["Nome", "Data", "Horas"])
    
    df = pd.read_csv(ARQUIVO)
    if "Data" in df.columns:
        df["Data"] = pd.to_datetime(df["Data"], errors="coerce")
    return df

def salvar_registros(df):
    # Garante que a Data sempre seja string YYYY-MM-DD
    if "Data" in df.columns:
        df["Data"] = pd.to_datetime(df["Data"], errors="coerce").dt.strftime("%Y-%m-%d")
    df.to_csv(ARQUIVO, index=False)

def carregar_pessoas():
    if not os.path.exists(ARQUIVO_PESSOAS):
        return []
    df = pd.read_csv(ARQUIVO_PESSOAS)
    return df["Nome"].tolist()

def salvar_pessoas(lista):
    df = pd.DataFrame(lista, columns=["Nome"])
    df.to_csv(ARQUIVO_PESSOAS, index=False)

def registrar_ida(nome, horas):
    hoje = datetime.date.today().strftime("%Y-%m-%d")  # Salva como string formatada
    df = carregar_registros()
    novo = pd.DataFrame([[nome, hoje, horas]], columns=["Nome", "Data", "Horas"])
    df = pd.concat([df, novo], ignore_index=True)
    salvar_registros(df)
    st.success(f"✔ Ida registrada para {nome} em {hoje} ({horas}h)")

def mostrar_resumo(nome):
    df = carregar_registros()
    hoje = datetime.date.today()

    if df.empty:
        st.warning("Nenhum registro encontrado ainda.")
        return

    # Filtra registros
    if nome == "Todos":
        df_filtrado = df.copy()
    else:
        df_filtrado = df[df["Nome"] == nome]

    if df_filtrado.empty:
        st.subheader(f"Resumo de {nome}")
        st.info(f"{nome} ainda não tem registros de idas.")
        st.write("🏋️ Total de idas: **0**")
        st.write("⏱️ Total de horas: **0h**")
        st.write("📅 Idas neste mês: **0**")
        st.write("⏱️ Horas neste mês: **0h**")
        return

    # Converte novamente para datetime (garantia extra)
    df_filtrado["Data"] = pd.to_datetime(df_filtrado["Data"], errors="coerce")

    # Cálculos
    total_idas = len(df_filtrado)
    total_horas = df_filtrado["Horas"].sum()

    idas_mes = len(df_filtrado[(df_filtrado["Data"].dt.year == hoje.year) &
                               (df_filtrado["Data"].dt.month == hoje.month)])
    horas_mes = df_filtrado[(df_filtrado["Data"].dt.year == hoje.year) &
                            (df_filtrado["Data"].dt.month == hoje.month)]["Horas"].sum()

    # Exibição
    st.subheader(f"Resumo de {nome}")
    st.write(f"🏋️ Total de idas: **{total_idas}**")
    st.write(f"⏱️ Total de horas: **{total_horas:.1f}h**")
    st.write(f"📅 Idas neste mês: **{idas_mes}**")
    st.write(f"⏱️ Horas neste mês: **{horas_mes:.1f}h**")

    # Tabela
    st.dataframe(df_filtrado.sort_values(by="Data", ascending=False))

    # Gráficos
    contagem = df_filtrado.groupby(df_filtrado["Data"].dt.date).size()
    st.line_chart(contagem)

    horas_dia = df_filtrado.groupby(df_filtrado["Data"].dt.date)["Horas"].sum()
    st.bar_chart(horas_dia)

def mostrar_ranking(periodo="semanal"):
    df = carregar_registros()
    pessoas = carregar_pessoas()
    hoje = datetime.date.today()

    if not pessoas:
        st.warning("Nenhuma pessoa cadastrada.")
        return

    # Ranking base
    if not df.empty:
        df["Data"] = pd.to_datetime(df["Data"], errors="coerce")
        df["Ano"] = df["Data"].dt.isocalendar().year

        if periodo == "semanal":
            df["Semana"] = df["Data"].dt.isocalendar().week
            filtro = (df["Ano"] == hoje.year) & (df["Semana"] == hoje.isocalendar()[1])
            titulo = "🏆 Ranking Semanal"
        else:
            filtro = (df["Data"].dt.year == hoje.year) & (df["Data"].dt.month == hoje.month)
            titulo = "🏆 Ranking Mensal"

        df_periodo = df[filtro]

        ranking = df_periodo.groupby("Nome").agg(
            Idas=("Nome", "count"),
            Horas=("Horas", "sum")
        ).reset_index()
    else:
        ranking = pd.DataFrame(columns=["Nome", "Idas", "Horas"])
        titulo = "🏆 Ranking"

    # Garante que todos apareçam
    df_completo = pd.DataFrame({"Nome": pessoas})
    ranking = df_completo.merge(ranking, on="Nome", how="left").fillna(0)

    # Ordena
    ranking = ranking.sort_values(by=["Idas", "Horas"], ascending=False)

    st.subheader(titulo)
    st.dataframe(ranking)

    st.bar_chart(ranking.set_index("Nome")[["Idas", "Horas"]])

# --- Interface Streamlit ---
st.title("🏋️ Controle de Academia")

aba = st.sidebar.radio("Navegação", ["Registrar ida", "Resumo", "Ranking Semanal", "Ranking Mensal", "Gerenciar pessoas"])

pessoas_existentes = carregar_pessoas()

# Aba Registrar ida
if aba == "Registrar ida":
    if pessoas_existentes:
        nome = st.selectbox("Quem foi à academia?", pessoas_existentes)
        horas = st.number_input("Quantas horas de treino?", min_value=0.5, max_value=6.0, step=0.5, value=1.0)
        if st.button("Registrar ida de hoje"):
            registrar_ida(nome, horas)
    else:
        st.warning("Nenhuma pessoa cadastrada. Vá em 'Gerenciar pessoas' para adicionar.")

# Aba Resumo
elif aba == "Resumo":
    if pessoas_existentes:
        escolha = st.selectbox("Mostrar resumo de:", pessoas_existentes + ["Todos"])
        mostrar_resumo(escolha)
    else:
        st.warning("Nenhum dado disponível ainda.")

# Ranking semanal
elif aba == "Ranking Semanal":
    mostrar_ranking("semanal")

# Ranking mensal
elif aba == "Ranking Mensal":
    mostrar_ranking("mensal")

# Aba Gerenciar pessoas
elif aba == "Gerenciar pessoas":
    st.subheader("Cadastrar nova pessoa")
    novo_nome = st.text_input("Nome da pessoa:")

    if st.button("Adicionar pessoa"):
        if novo_nome.strip() == "":
            st.error("Digite um nome válido.")
        elif novo_nome in pessoas_existentes:
            st.warning("Essa pessoa já está cadastrada.")
        else:
            pessoas_existentes.append(novo_nome)
            salvar_pessoas(pessoas_existentes)
            st.success(f"{novo_nome} adicionada com sucesso! 🚀")


