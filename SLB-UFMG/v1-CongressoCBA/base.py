# ==============================================================================
# ARQUIVO: base.py
# OBJETIVO: Parametros globais, classes da bateria e da rede, função main,
#           carregamento e tratamento dos dados CSV, plot e print dos resultados
# ==============================================================================

import pandas as pd
from dataclasses import dataclass
import balancopotencia
import os

#PARAMETROS GLOBAIS DE TEMPO
NUMERO_DE_DIAS = 365

# PARAMETROS de DATAS E DIAS para verificacao do Posto Horario Tarifario
FERIADOS_NACIONAIS_FIXOS = [
    "01/01",    # Confraternização Universal
    "21/04",    # Tiradentes
    "01/05",    # Dia do Trabalho
    "07/09",    # Independência
    "12/10",    # Nossa Senhora Aparecida
    "02/11",    # Finados
    "15/11",    # Proclamação da República
    "25/12"     # Natal
]
DIAS_FINAL_DE_SEMANA = [
    "Saturday",
    "Sunday"
]

# CLASSE COM PARAMETROS E VARIAVEIS DA BATERIA
@dataclass
class Bateria:
    SOC_INICIAL = 0.3                                     # Estado de carga inicial (fração 0..1)
    SOC_MAX = 1.0                                         # Limite máximo do SOC
    SOC_MIN = 0.2                                         # Limite minimo do SOC
    DOD_MAX_ciclo = SOC_MAX - SOC_MIN                     # Limite máximo de operação de descarga por ciclo da bateria
    RENDIMENTO_CARGA = 0.95                               # Eficiência do carregamento
    RENDIMENTO_DESCARGA = 0.95                            # Eficiência da descarga
    TENSAO_NOMINAL_V = 363.0                              # Tensão nominal para conversão kWh <-> Ah
    POTENCIA_NOMINAL_KW = 85                              # Potencia nominal da bateria (kW)
    CAPACIDADE_NOMINAL_KWH = 265                          # Capacidade nominal de energia (kWh) (para segunda vida da bateria)
    CAPACIDADE_NOMINAL_AH = (CAPACIDADE_NOMINAL_KWH /
                             TENSAO_NOMINAL_V) * 1000     # Capacidade nominal de energia (kWh) (para segunda vida da bateria)
    capacidade_min_kWh = SOC_MIN * CAPACIDADE_NOMINAL_KWH # Limite de capacidade da bateria em kWh
    QLOSS_i = 0.0867                                      # Qlossp inicial no modelo de degradação (equação 11 - artigo 2024)
    CAPACIDADE_AH_CICLO = (CAPACIDADE_NOMINAL_AH *        # Capacidade de carga Ah maximo em um ciclo de carga/descarga da bateria
                           DOD_MAX_ciclo)

    # Parâmetros do modelo de degradacao por ciclo (equação 11 - artigo 2014)
    B = 0.243847
    Ea = 5505.91
    K = 7150
    z = 0.252186

    capacidade_atual_kWh: float                           # Estado de Carga Máximo da bateria (kWh) atualizado conforme for degradado
    carga_bateria_atual_kWh : float                       # Estado de Carga acumulativo da bateria (kWh)
    Qdiss : list[float]                                   # Registro dos Estados de Carga Máximo da bateria, conforme é degradado (pu)
    SOC_atual: list[float]                                # Registro dos Estados de Cargas da bateria (pu) em cada intervalo de hora
    fluxo_bateria_kW : list[float]                        # Registro das potencias que entram ou saem da bateria (kW) em cada intervalo de hora
    C_rate : list[float]                                  # Taxa de Carga ou Descarga da bateria
    delta_carga_Ah: list[float]                           # Fluxo de Ampere-hora que passa pela bateria em um determinado instante (delta Ah)
    carga_bateria_Ah : list[float]                        # Estado de Carga acumulativo da bateria (Ah)

    Qloss : list[float]                                   # Perda total de capacidade (degradação) da bateria de segunda vida, até determinado instante
    delta_Qloss : list[float]                             # Perda da capacidade da bateria em determinado intervalo em que o fluxo passa por ela
    Qloss_p : float                                       # Perda total de capacidade (degradação) da bateria de primeira vida. Sendo o Qlossp inicial do modelo de degradação 11

    acumulador_carga: float                               # Descarga ou carga fracionária acumulativa da bateria
    aux_ciclos: list[float]                               # Contador do ciclo atual de carga/descarga da bateria
    contador_ciclos: list[float]                          # Contador de ciclos totais de carga/descarga da bateria

    def calcula_tensao_bateria(self):                     # Funcao para calcular a tensao da bateria em funcao da carga Ah
        return self.TENSAO_NOMINAL_V                      # Por enquanto utilizaremos a TENSÃO_NOMINAL, mas depois sera aplicado algum modelo de tensão

# CLASSE COM PARAMETROS E VARIAVEIS DA REDE
@dataclass
class Rede:                                               # Fluxo da Rede: Consumo (+) ou Injeção (-)
    fluxo_rede_kW : list[float]                           # Registro das potencias consumidas ou injetadas na rede (kW) em cada intervalo de hora

# Importando CSV, carregando Dados CAD3 e os tratando em um Data Frame
def carregar_dados(path_dados="DADOS_CAD3_2023_1h_Carla_tratados.csv"):

    # Carrega os dados do CSV, limpa e retorna o DataFrame
    try:
        # Tenta ler o arquivo com encoding padrão
        dados_lidos = pd.read_csv(path_dados, header=None, skiprows = 4, nrows=8764, sep=";", decimal=",")
    except UnicodeDecodeError:
        # Se falhar, tenta com 'latin1', comum em arquivos gerados no Brasil
        dados_lidos = pd.read_csv(path_dados, header=None, skiprows = 4, nrows=8764, encoding='latin1', sep=";", decimal=",")

    # Colunas de dados presentes na planilha de DADOS CAD3 2023
    dados_lidos.columns = [
        'Data', 'Dia da Semana', 'Hora', 'Temperatura (°C)',
        'Geracao FV (kW)', 'Consumo Rede (kW)', 'Injecao Rede (kW)',
        'ERE (kWh)', 'Carga CAD3 (kW)'
    ]
    # Guardando em um novo Data Frame apenas as colunas de dados pertinentes e a retornando
    # Excluindo as colunas de ERE e de consumo e injeção da rede
    dados_lidos = dados_lidos.drop(columns=['Consumo Rede (kW)', 'Injecao Rede (kW)', 'ERE (kWh)'])

    return dados_lidos

# Main --> onde o codigo comeca a ser compilado
if __name__ == "__main__":

    # Tirando o limite de colunas e linhas no print no console
    #pd.set_option('display.max_columns', None)
    #pd.set_option('display.max_rows', None)

    # Carrega os dados de geração e consumo obtidos do CSV
    df_dados_entrada = carregar_dados()

    # Obtendo o intervalo de medicao a partir do csv de entrada
    Hora = df_dados_entrada['Hora'].tolist()
    intervalo_medicao = Hora[1] - Hora[0]

    if intervalo_medicao == 1:    # Caso o intervalo de medição for de 1 em 1 hora
        pontos = 24
        delta_t_hrs = intervalo_medicao
    elif intervalo_medicao == 15:   # Caso o intervalo de medição for de 15 em 15 minutos
        pontos = 96
        delta_t_hrs = intervalo_medicao / 60
    else:
        pontos = 0
        delta_t_hrs = 0
    # Calcula tamanho do vetor --> quantidade total de medições e interações
    tamanho_vetor = NUMERO_DE_DIAS * pontos

    print("Carregando parâmetros do sistema (kW/kWh)...")

    # Definindo e inicializando instancias de uma bateria e de uma rede
    bat1 = Bateria(fluxo_bateria_kW = [0.0] * tamanho_vetor,
                   carga_bateria_atual_kWh = Bateria.SOC_INICIAL * Bateria.CAPACIDADE_NOMINAL_KWH,
                   SOC_atual = [0.0] * tamanho_vetor,
                   capacidade_atual_kWh = Bateria.SOC_MAX * Bateria.CAPACIDADE_NOMINAL_KWH,
                   C_rate = [0.0] * tamanho_vetor,
                   carga_bateria_Ah = [0.0] * tamanho_vetor,
                   delta_carga_Ah = [0.0] * tamanho_vetor,
                   Qloss = [1.0] * tamanho_vetor,
                   delta_Qloss = [0.0] * tamanho_vetor,
                   Qdiss = [0.0] * tamanho_vetor,
                   Qloss_p = Bateria.QLOSS_i,
                   acumulador_carga = 0.0,
                   aux_ciclos = [0.0] * tamanho_vetor,
                   contador_ciclos =  [0.0] * tamanho_vetor)

    rede1 = Rede(fluxo_rede_kW = [0.0] * tamanho_vetor)

    # Executa a Simulação de Potência
    print("\nIniciando simulação energética...")
    df_simulacao = balancopotencia.simular_potencia(df_dados_entrada, bat1, rede1, delta_t_hrs, tamanho_vetor)

    # Imprimindo degradação total da bateria em porcertagem ao final do ano
    print("\nPerda total da capacidade da bateria ao final do ano:")
    print("Qloss =", round(bat1.Qloss[tamanho_vetor - 1]*100, 2), "%")

    # Une os dados de entrada originais com os resultados da simulação em uma única tabela
    df_completo = pd.concat([df_dados_entrada.reset_index(drop=True), df_simulacao.reset_index(drop=True)], axis=1)

    # Salvar os resultados no CSV
    df_completo.to_csv("resultado_simulacao_balanco_potencia.csv", index=False, sep=';', decimal=',', float_format="%.5f")

    # Abrindo o csv automaticamente após rodar o código
    os.startfile("resultado_simulacao_balanco_potencia.csv")

    print("\n--- PROCESSAMENTO CONCLUÍDO ---")