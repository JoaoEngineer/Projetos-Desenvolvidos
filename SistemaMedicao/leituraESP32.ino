#include <Arduino.h>
#include <math.h>

// Pinos analogicos
#define pin_i 35
#define pin_v 34

// Configuracao do ADC continuo
#define ADC_PINS_COUNT 2
#define CONVERSIONS_PER_PIN 10
#define ADC_SAMP_FREQ 20000

// Quantidade de amostras/leituras usadas para calcular RMS e potencia ativa
#define AMOSTRAS_RMS 333

// Ordem dos canais
uint8_t adc_pins_list[ADC_PINS_COUNT] = {
  pin_i,
  pin_v
};

// Sinalizacao da interrupcao
volatile bool adc_conversion_done = false;

// Resultados do ADC
adc_continuous_result_t *adc_results = nullptr;

// ---------------- Energia ----------------
double energia_J  = 0.0;          // Energia acumulada em joules (W.s)
double energia_Wh = 0.0;          // Energia acumulada em watt-hora
uint32_t t_inicio_janela_us = 0;  // Inicio da janela atual

// Prototipo da interrupcao
void ARDUINO_ISR_ATTR adcComplete();

void setup() {
  Serial.begin(921600);
  delay(1000);

  pinMode(pin_i, INPUT);
  pinMode(pin_v, INPUT);

  Serial.println("Iniciando ADC continuo...");

  analogContinuousSetWidth(12);
  analogContinuousSetAtten(ADC_11db);

  analogContinuous(
    adc_pins_list,
    ADC_PINS_COUNT,
    CONVERSIONS_PER_PIN,
    ADC_SAMP_FREQ,
    &adcComplete
  );

  if (!analogContinuousStart()) {
    Serial.println("ERRO: falha ao iniciar ADC!");
    while (true) {
      delay(1000);
    }
  }

  t_inicio_janela_us = micros();

  Serial.println("ADC iniciado!");
  Serial.println("CORRENTE,TENSAO,VRMS,IRMS,POT_INSTANTANEA,POT_ATIVA,ENERGIA_WH");
}

void loop() {
  if (adc_conversion_done) {
    adc_conversion_done = false;

    if (analogContinuousRead(&adc_results, 0)) {
      if (adc_results != nullptr) {
        uint32_t agora_us = micros();

        float tensao_gpio35 = adc_results[0].avg_read_mvolts;
        float tensao_gpio34 = adc_results[1].avg_read_mvolts;

        // Conversao para grandezas originais (garantindo divisao em ponto flutuante)
        float tensao_orig = ((tensao_gpio34 - 1650.0f) * 285.0f) / 1000.0f;
        float corrente_orig = ((tensao_gpio35 - 1660.0f) / 20.0f) / 185.0f;

        // Acumuladores para as grandezas eletricas
        static float soma_quadrados_v = 0.0f;
        static float soma_quadrados_i = 0.0f;
        static float soma_potencia = 0.0f;
        static int contador = 0;

        static float Vrms = 0.0f;
        static float Irms = 0.0f;
        static float potencia_ativa = 0.0f;

        // Potencia instantanea real
        float potencia_instantanea = tensao_orig * corrente_orig;

        // Acumulacao dos valores
        soma_quadrados_v += tensao_orig * tensao_orig;
        soma_quadrados_i += corrente_orig * corrente_orig;
        soma_potencia += potencia_instantanea;
        contador++;

        if (contador >= AMOSTRAS_RMS) {
          Vrms = sqrtf(soma_quadrados_v / contador);
          Irms = sqrtf(soma_quadrados_i / contador);
          potencia_ativa = soma_potencia / contador;

          // ---------- Metodo de Calculo de Energia ----------
          double dt_s = (double)(agora_us - t_inicio_janela_us) / 1000000.0;
          t_inicio_janela_us = agora_us;

          energia_J  += (double)potencia_ativa * dt_s;
          energia_Wh  = energia_J / 3600.0;

          // Reinicializacao dos acumuladores
          soma_quadrados_v = 0.0f;
          soma_quadrados_i = 0.0f;
          soma_potencia = 0.0f;
          contador = 0;
        }

        // Envio dos dados incluindo a energia acumulada em Wh
        Serial.printf(
          "%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.6f\n",
          corrente_orig,
          tensao_orig,
          Vrms,
          Irms,
          potencia_instantanea,
          potencia_ativa,
          energia_Wh
        );
      }
    }
  }
}

// Interrupcao de conclusao do lote
void ARDUINO_ISR_ATTR adcComplete() {
  adc_conversion_done = true;
}
