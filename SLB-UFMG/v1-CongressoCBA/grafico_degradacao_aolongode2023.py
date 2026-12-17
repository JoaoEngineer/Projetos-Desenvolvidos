import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter

# Ler arquivo CSV
df = pd.read_csv(
    "resultado_simulacao_balanco_potencia.csv",
    sep=';'
)

# Converter coluna Qdiss para número
df['Qdiss'] = (
    df['Qdiss']
    .str.replace(',', '.', regex=False)
    .astype(float)
)
df['Qdiss (%)'] = df['Qdiss'] * 100  # Passando para porcentagem

# Criar eixo temporal horário
datas = pd.date_range(
    start='2023-01-01 00:00',
    periods=len(df),
    freq='h'
)

# Plot
plt.figure(figsize=(12,7))
plt.plot(datas,
         df['Qdiss (%)'],
         linewidth=2,
         color='green',
         label='Qdiss')
# Formatando Grafico
plt.ylabel('Capacidade Relativa da Bateria (%)', fontsize=15)
plt.xlabel('Data', fontsize=15)
plt.grid(True)
# Ajustando escalas do gráfico
plt.ylim(97.5, 100)
plt.xlim(
    pd.Timestamp('2023-01-01'),
    pd.Timestamp('2023-12-31')
)
# Ajustando tamanho da fonte dos titulos dos eixos
plt.tick_params(axis='x', labelsize=15)
plt.tick_params(axis='y', labelsize=15)

# Trocando separador decimal de ponto para virgula
plt.gca().yaxis.set_major_formatter(
    FuncFormatter(lambda x, pos: f'{x:.1f}'.replace('.', ','))
)

# Configurando rotulos de datas no eixo horizontal
plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m/%y'))

plt.setp(plt.gca().get_xticklabels(), ha='left')   # Deslocando rotulo de data para a direita
plt.xticks(rotation=25)                            # Rotacionado rotulo de data em 25 graus

plt.tight_layout()
plt.show()