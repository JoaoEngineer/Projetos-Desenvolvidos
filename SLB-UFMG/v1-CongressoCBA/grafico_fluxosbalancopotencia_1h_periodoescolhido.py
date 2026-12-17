import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import FuncFormatter

# Período que será usado para o gráfico (Formato: 'AAAA-MM-DD HH:MM')
periodo_inicial = '2023-03-01 00:00'
periodo_final = '2023-03-31 23:00'

# Ler arquivo CSV para situação com bateria
dados_combateria = pd.read_csv(
    "resultado_simulacao_balanco_potencia.csv",
    header=None, skiprows = 1, nrows=8761, sep=";", decimal=',', encoding='latin1'
)
dados_combateria.columns = [
        'Data', 'Dia da Semana', 'Hora', 'Temperatura (°C)',
        'Geracao FV (kW)', 'Carga CAD3 (kW)', 'Saldo (kW)',
        'Bateria (kW)', 'Rede (kW)', 'Carga (Ah)', 'C-rate',
        'SOC atual', 'delta Qloss', 'Qdiss', 'Qloss', 'Ciclo',
        'Geracao FV PTP (%)', 'Bateria PTP (%)', 'Rede PTP (%)'
]

# Ler arquivo CSV para situação sem bateria
dados_sembateria = pd.read_csv(
    "DADOS_CAD3_2023_1h_Carla_tratados.csv",
    header=None, skiprows = 4, nrows=8764, sep=";", decimal=',', encoding='latin1'
)
dados_sembateria.columns = [
        'Data', 'Dia da Semana', 'Hora', 'Temperatura (°C)',
        'Geracao FV (kW)', 'Rede + (kW)', 'Rede - (kW)',
        'ERE (kWh)', 'Carga CAD3 (kW)'
]
# Garantir que as colunas sejam numéricas para calculo do fluxo da rede
dados_sembateria['Rede + (kW)'] = pd.to_numeric(
    dados_sembateria['Rede + (kW)'],
    errors='coerce'
)
dados_sembateria['Rede - (kW)'] = pd.to_numeric(
    dados_sembateria['Rede - (kW)'],
    errors='coerce'
)
# Calcular o fluxo da rede, adicionando nova coluna no dataframe
dados_sembateria['Rede (kW)'] = (
    dados_sembateria['Rede + (kW)'] -
    dados_sembateria['Rede - (kW)']
)

# Criar eixo temporal horário
dados_combateria.index = pd.date_range(
    start='2023-01-01 01:00',
    periods=len(dados_combateria),
    freq='h'
)
dados_sembateria.index = pd.date_range(
    start='2023-01-01 01:00',
    periods=len(dados_sembateria),
    freq='h'
)
# Recorte da planilha para o período escolhido
dados_combateria_tempofiltrado = dados_combateria.loc[periodo_inicial:periodo_final]
dados_sembateria_tempofiltrado = dados_sembateria.loc[periodo_inicial:periodo_final]

# Plot
fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

# Grafico 1 --> Fluxos de Potencia ao longo do ano de 2023
axes[0].plot(
    dados_combateria_tempofiltrado.index,
    dados_combateria_tempofiltrado['Carga CAD3 (kW)'],
    label='Carga CAD3'
)
axes[0].plot(
    dados_combateria_tempofiltrado.index,
    dados_combateria_tempofiltrado['Geracao FV (kW)'],
    label='Geração FV'
)
axes[0].plot(
    dados_combateria_tempofiltrado.index,
    dados_combateria_tempofiltrado['Bateria (kW)'],
    label='Bateria'
)
axes[0].plot(
    dados_combateria_tempofiltrado.index,
    dados_combateria_tempofiltrado['Rede (kW)'],
    label='Rede (com bateria)'
)
axes[0].plot(
    dados_sembateria_tempofiltrado.index,
    dados_sembateria_tempofiltrado['Rede (kW)'],
    linestyle='--',
    color='gray',
    label='Rede (sem bateria)'
)
axes[0].set_ylabel('Fluxos de Potência (kW)', fontsize=15)
axes[0].legend(fontsize=12)
axes[0].grid(True, alpha=0.3)                         # Grades com transparencia ajustada
axes[0].tick_params(axis='x', labelbottom=False)      # Remove os rotulos de data do grafico de cima
axes[0].yaxis.set_major_locator(MultipleLocator(20))  # Escala do eixo y indo de 20 em 20

# Grafico 2 --> SOC da bateria ao longo do ano de 2023
axes[1].plot(
    dados_combateria_tempofiltrado.index,
    dados_combateria_tempofiltrado['SOC atual'],
    color='green',
    label='SOC atual'
)
axes[1].set_ylabel('Estado de Carga da Bateria (pu)', fontsize=14)
axes[1].set_xlabel('Data', fontsize=15)
axes[1].grid(True, alpha=0.3)                      # Grades com transparencia ajustada
axes[1].set_xlim(                                  # Ajustando escalas do gráfico
    pd.Timestamp(periodo_inicial),
    pd.Timestamp(periodo_final)
)
# AJustando tamanho fonte dos valores dos eixos
axes[1].tick_params(axis='x', labelsize=15)
axes[1].tick_params(axis='y', labelsize=15)
axes[0].tick_params(axis='y', labelsize=15)

# Trocando separador decimal de ponto para virgula
plt.gca().yaxis.set_major_formatter(
    FuncFormatter(lambda x, pos: f'{x:.1f}'.replace('.', ','))
)
# Configurando rotulos de datas no eixo horizontal
plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
plt.gca().xaxis.set_major_formatter(
    mdates.DateFormatter('%d/%m/%y')          # Colocar %H:%M para ter hora também
)
#plt.setp(plt.gca().get_xticklabels(), ha='left')   # Deslocando rotulo de data para a direita (usar isso para um mês)

plt.subplots_adjust(hspace=0)           # Sem espaço entre os gráficos
plt.xticks(rotation=25)                 # Rotacionado rotulo de data em 25 graus
plt.tight_layout()
plt.show()