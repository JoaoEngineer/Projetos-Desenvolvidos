import pandas as pd
import matplotlib.pyplot as plt

df_entrada = pd.read_csv("resultado_simulacao_balanco_potencia_estrategia1.csv", header=None, skiprows = 1, nrows=8761, sep=";", decimal=',', encoding='latin1')

df_entrada.columns = [
    'Data', 'Dia da Semana', 'Hora', 'Temperatura (°C)', 'P_UFV (kW)', 'P_Carga CAD3 (kW)',
    'Saldo (kW)', 'P_Bateria (kW)', 'P_Rede+ (kW)', 'P_Rede- (kW)', 'ERE (kWh)', 'Carga (Ah)',
    'C-rate (1/h)', 'SOC (pu)', 'delta Qloss (pu)', 'Qloss (pu)', 'Qdis (pu)', 'Ciclos',
    'P_UFV_to_Bat (kW)', 'P_Bat_to_CAD3 (kW)', 'P_Rede_to_Bat (kW)', 'Eficiencia Carga Bat (pu)',
    'Eficiencia Descarga Bat (pu)', 'P_UFV_PTP (%)', 'P_Rede_PTP (%)', 'P_Bat_PTP (%)'
]

# Converter Data para datetime
df_entrada['Data'] = pd.to_datetime(df_entrada['Data'], format='%d/%m/%y')

# Selecionando somente as colunas de interesse
df_entrada = df_entrada[
    ['Data',
     'Hora',
     'P_Carga CAD3 (kW)',
     'P_UFV_PTP (%)',
     'P_Bat_PTP (%)',
     'P_Rede_PTP (%)']
].copy()

# Mantendo somente as linhas do posto horario tarifario Ponta
df_ptp = df_entrada[(df_entrada['P_UFV_PTP (%)'] != 0) |
             (df_entrada['P_Bat_PTP (%)'] != 0) |
             (df_entrada['P_Rede_PTP (%)'] != 0)]
#print(df_ptp)

# Coluna do mês
df_ptp['Mes'] = df_ptp['Data'].dt.month
nomes_meses = [
    '01/23', '02/23', '03/23', '04/23',
    '05/23', '06/23', '07/23', '08/23',
    '09/23', '10/23', '11/23', '12/23'
]

# Calcula média mensal
mensal = df_ptp.groupby('Mes').agg({
    'P_UFV_PTP (%)': 'mean',
    'P_Bat_PTP (%)': 'mean',
    'P_Rede_PTP (%)': 'mean',
})

mensal.index = [nomes_meses[i - 1] for i in mensal.index]
print(mensal)

mensal.to_excel("saida_suprimento_carga.xlsx", index=True, float_format="%.3f")

# Plotando o grafico de colunas empilhadas mensalmente
ax = mensal.plot(
    kind='bar',
    stacked=True,
    figsize=(12, 6),
    color=['orange', 'green', '#B22222']
)

# Configurando e formatando o grafico
ax.set_xlabel('Mês', fontsize=15)
ax.set_ylabel('Suprimento da carga CAD3 no posto tarifário Ponta (%)', fontsize=13)
ax.set_ylim(0, 105)
# Grade horizontal
ax.grid(
    axis='y',
    alpha=0.3
)
ax.tick_params(axis='x', labelsize=15)
ax.tick_params(axis='y', labelsize=15)
ax.legend(labels=['Geração FV', 'Bateria', 'Rede'], fontsize=15)

plt.xticks(rotation=25)                 # Rotacionado rotulo de data em 25 graus
plt.tight_layout()
plt.show()