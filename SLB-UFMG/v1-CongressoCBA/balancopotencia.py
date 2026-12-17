# ======================================================================
# ARQUIVO: balancopotencia.py
# OBJETIVO: Simulação do fluxo de potencia de um sistema elétrico:
#           carga (consumo), concessionária (rede) geração fotovoltaica
#           (FV), e um sistema de armazenamento por bateria.
# ======================================================================

import pandas as pd
import base
import degradacao

# b1 --> aponta para a instancia da bateria 1
# r1 --> aponta para a instancia da rede 1

# Fluxo da Bateria: Carga (+) ou Descarga (-)
# Fluxo da Rede: Consumo (+) ou Injeção (-)

def simular_potencia(df_dados, b1, r1, delta_t_hrs, tamanho_vetor):

    Temperatura_C = df_dados['Temperatura (°C)'].tolist()
    carga_CAD3_kW = df_dados['Carga CAD3 (kW)'].tolist()
    geracao_kW = df_dados['Geracao FV (kW)'].tolist()
    saldo_kW: list[float] = [0.0] * tamanho_vetor

    # Iniciando loop da simulacao de potencia indo da hora 1 até 8760
    for i in range(tamanho_vetor):

        #Calcula o saldo elétrico: Positivo = Geracao FV (kW) > Carga (kW) ; Negativo = Carga (kW) > Geracao FV (kW)
        saldo_kW[i] = geracao_kW[i] - carga_CAD3_kW[i]

        # SITUAÇÃO 1 --> SALDO POSITIVO: CARREGA BATERIA
        if saldo_kW[i] >= 0:

            # Verifica se a bateria ainda tem espaço para ser carregada
            if b1.carga_bateria_atual_kWh < b1.capacidade_atual_kWh:

                # Atualiza potencia restante (kW) que a bateria pode consumir
                potencia_restante_kW = (b1.capacidade_atual_kWh - b1.carga_bateria_atual_kWh) / delta_t_hrs

                # Potência máxima que pode ser absorvida neste intervalo
                potencia_max_carga_kW = potencia_restante_kW / b1.RENDIMENTO_CARGA

                # Verifica se o saldo neste instante cabe por completo na bateria
                if potencia_max_carga_kW >= saldo_kW[i]:

                    # Guarda resultado do fluxo de potência que entrou na bateria neste intervalo de tempo
                    b1.fluxo_bateria_kW[i] = saldo_kW[i]

                    # Atualiza a carga da bateria, considerando seu rendimento de carga
                    b1.carga_bateria_atual_kWh += (b1.fluxo_bateria_kW[i] * delta_t_hrs) * b1.RENDIMENTO_CARGA

                # A bateria não pode ser carregada com todo este saldo disponivel no intervalo de tempo, logo...
                # Enche a Bateria até o máximo, e o que sobra injeta na rede
                else:
                    b1.fluxo_bateria_kW[i] = potencia_max_carga_kW
                    b1.carga_bateria_atual_kWh = b1.capacidade_atual_kWh
                    r1.fluxo_rede_kW[i] = potencia_max_carga_kW - saldo_kW[i]

            #Injeta tudo na rede
            else:
                r1.fluxo_rede_kW[i] = -saldo_kW[i]

        #SITUAÇÃO 2 --> SALDO NEGATIVO: DESCARREGA BATERIA
        if saldo_kW[i] < 0:
            demanda_kW = -saldo_kW[i]

            # Chama funcao para verificar se o instante i está no Posto Tarifário Ponta
            if confere_posto_tarifario(df_dados, i):

                # Verifica se a bateria tem carga para descarregar
                if b1.carga_bateria_atual_kWh > b1.capacidade_min_kWh:

                    # Atualiza potencia restante (kW) que a bateria pode transferir
                    potencia_restante_kW = (b1.carga_bateria_atual_kWh  - b1.capacidade_min_kWh) / delta_t_hrs

                    # Potência máxima que a bateria consegue entregar ao sistema neste intervalo
                    potencia_max_descarga_kW = potencia_restante_kW * b1.RENDIMENTO_DESCARGA

                    # Verifica se a demanda neste instante é suprida por completo pela bateria
                    if potencia_max_descarga_kW >= demanda_kW:

                        # Guarda resultado do fluxo de potência que saiu da bateria neste intervalo de tempo
                        b1.fluxo_bateria_kW[i] = -demanda_kW

                        # Atualiza a carga da bateria, considerando seu rendimento de descarga
                        b1.carga_bateria_atual_kWh -= (demanda_kW * delta_t_hrs) / b1.RENDIMENTO_DESCARGA

                    # A bateria não supre toda a demanda do intervalo de tempo, logo...
                    # Esvazia a Bateria até o mínimo, e o resto é suprido pela rede
                    else:
                        b1.fluxo_bateria_kW[i] = -potencia_max_descarga_kW
                        b1.carga_bateria_atual_kWh = b1.capacidade_min_kWh
                        r1.fluxo_rede_kW[i] = demanda_kW - potencia_max_descarga_kW

                # Consome toda a demanda pela rede
                else:
                    r1.fluxo_rede_kW[i] = demanda_kW
            # Consome toda a demanda pela rede
            else:
                r1.fluxo_rede_kW[i] = demanda_kW

        # Registrando o SOC atual, passando a unidade de [kWh] para [pu] ...
        # ... usando a capacidade_atual do passo anterior
        b1.SOC_atual[i] = b1.carga_bateria_atual_kWh / b1.capacidade_atual_kWh

        # Chama funcao do arquivo degradacao.py para aplicar a perda de capacidade na bateria
        degradacao.perda_capacidade_bateria(b1, i, delta_t_hrs, Temperatura_C)

        # Chama funcao do arquivo degradacao.py para fazer a contagem de ciclos de carga e descarga da bateria
        degradacao.contagem_ciclos_bateria(b1, i, delta_t_hrs)

    # Retorna o histórico dos valores obtidos formatado como uma tabela do Pandas
    return pd.DataFrame({'Saldo (kW)': saldo_kW,
                         'Bateria (kW)': b1.fluxo_bateria_kW,
                         'Rede (kW)': r1.fluxo_rede_kW,
                         'Carga (Ah)': b1.carga_bateria_Ah,
                         'C-rate': b1.C_rate,
                         'SOC atual': b1.SOC_atual,
                         'delta Qloss': b1.delta_Qloss,
                         'Qdiss' : b1.Qdiss,
                         'Qloss': b1.Qloss,
                         'Ciclos': b1.contador_ciclos
                         })

def confere_posto_tarifario(df_hp, i):

    # Pegando e guardando a hora, o dia e a data do instante de tempo
    hora_atual = int(df_hp['Hora'].iloc[i])
    dia_semana = str(df_hp['Dia da Semana'].iloc[i]).strip()
    data_atual = str(df_hp['Data'].iloc[i]).strip()
    # Pegando apenas DD/MM da data DD/MM/AAAA
    data_sem_ano = data_atual[:5]

    # Verificando se o instante de tempo atual é um DIA ÚTIL. Para isso...
    return (
        (18 <= hora_atual <= 20) and                         # ... a hora deve estar entre 17 e 20, ...
        not (dia_semana in base.DIAS_FINAL_DE_SEMANA) and    # ... o dia não deve ser um dia de final de semana (sabado ou domingo) e ...
        not (data_sem_ano in base.FERIADOS_NACIONAIS_FIXOS)  # ... a data não deve ser um feriado fixo nacional
    )                                                        # Obs: foi usado as horas 18 e 20 no teste condicional, pois na planilha o horario corresponde ao final do intervalo de tempo de determinada linha




