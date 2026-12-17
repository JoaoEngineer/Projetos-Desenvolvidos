# ==============================================================================
# ARQUIVO: degradacao.py
# OBJETIVO: Implementar o modelo empírico de degradação cíclica de um banco de
#           baterias, contabilizando os Ciclos Equivalentes e a
#           consequente redução da capacidade nominal (State of Health - SOH).
# ==============================================================================

import math

# b1 --> aponta para a instancia da bateria 1

# Constante dos gases em J/(mol . K)
R = 8.314

def perda_capacidade_bateria(b1, i, delta_t_hrs, Temp_C):

    # Passando a temperatura de Celsius para Kelvin
    T_bat_K = Temp_C[i] + 273.15

    # Calculo do C-rate, do delta Ah e da nova capacidade da bateria somente feito quando houver fluxo passando pela bateria
    if b1.fluxo_bateria_kW[i] != 0:
        # Calculando e registrando o valor de carga da bateria em Ah e do C_rate da bateria deste intervalo ...
        # ... usando a capacidade_atual do passo anterior
        b1.C_rate[i] = (abs(b1.fluxo_bateria_kW[i]) / b1.capacidade_atual_kWh)
        b1.delta_carga_Ah[i] = (abs(b1.fluxo_bateria_kW[i] * delta_t_hrs) / b1.calcula_tensao_bateria()) * 1000

        # Implementando o modelo de degradação da equação 11 do artigo de 2014
        numerador_exp = b1.Ea + (b1.K * b1.C_rate[i])
        denominador_exp = b1.z * R * T_bat_K
        exponencial = math.exp(-(numerador_exp / denominador_exp))
        b1.delta_Qloss[i] = \
            (
                (b1.delta_carga_Ah[i] / 150) *     # Divide o delta Ah por 150 pois temos 150 celulas em paralelo em nossa bateria de 363 Vnom
                b1.z *
                (b1.B ** (1/b1.z)) *
                exponencial *
                (b1.Qloss_p ** ((b1.z - 1)/b1.z))
            )
        b1.Qloss_p += b1.delta_Qloss[i]

        # Calcula a nova capacidade maxima da bateria, apos ela ser descarregada/carregada
        b1.capacidade_atual_kWh *= (1 - b1.delta_Qloss[i])

        # Trava de segurança para que a carga da bateria não ultrapasse sua capacidade atual
        if b1.carga_bateria_atual_kWh > b1.capacidade_atual_kWh:
            b1.carga_bateria_atual_kWh = b1.capacidade_atual_kWh

    # Registrando a nova capacidade  após o final do intervalo de hora, passando a unidade de [kWh] para [pu]
    b1.Qdiss[i] = b1.capacidade_atual_kWh / b1.CAPACIDADE_NOMINAL_KWH
    # Calculando a perda total de capacidade da bateria (pu)
    b1.Qloss[i] = (b1.Qloss_p - b1.QLOSS_i)
    # Registrando o valor acumulativo da carga na bateria (Ah)
    b1.carga_bateria_Ah[i] = sum(b1.delta_carga_Ah)

def contagem_ciclos_bateria(b1, i, delta_t_hrs):

    # Guardando o acumulativo de carga que passa pela bateria
    b1.acumulador_carga += b1.delta_carga_Ah[i]

    # Se o acumulo de carga Ah chegou na capacidade Ah do ciclo ...
    if b1.acumulador_carga >= b1.CAPACIDADE_AH_CICLO:
        # ... faz a contagem do ciclo da bateria
        b1.aux_ciclos[i] = 1
        b1.acumulador_carga = b1.CAPACIDADE_AH_CICLO - b1.acumulador_carga

        # Registra o valor de ciclos totais realizados pela bateria até o instante atual
        b1.contador_ciclos[i] = sum(b1.aux_ciclos)
