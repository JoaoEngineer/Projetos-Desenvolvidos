// BIBLIOTECAS

#include <LiquidCrystal_I2C.h> // Biblioteca para uso do display
#include <Wire.h>             // Biblioteca para uso de rotinas de comunicao I2C

// CONSTANTES

// Definindo uma constante para a velocidade de comunicação do serial
const int BAUD_RATE = 115200;

// Jumpers cinzas (conectando display)
#define SDA_display 21  // Pino D21 do ESP 
#define SCL_display 22  // Pino D22 do ESP

// VARIAVEIS GLOBAIS

// Definindo constantes para manipulacao dos tempos de delay de aglumas funcoes do codigo [USUARIO TROCAR AQUI DE ACORDO COM SUAS PREF]
uint32_t intervaloMedicaoSENSOR = 10;                            // Tempo que ocorre cada medição pelo sensor JSN-R04T (em segundos) 
uint32_t intervaloEnvioMQTT = 1;                                 // Tempo que ocorre cada envio para o servidor broker (em minutos)

uint32_t  ultimaMedicaoSENSOR;                                   // Registra o ultimo instante em que o sensor JSN-R04T fez sua medição
uint32_t  ultimoEnvioMQTT;                                       // Registra o ultimo instante em que foi enviado dados para o servidor broker

// Objeto lcd que recebe como parametros o endereco I2C e ...
// ... O numero de colunas e linhas do display
LiquidCrystal_I2C lcd(0x27, 16, 2);


void setup() 
{
  Serial.begin(BAUD_RATE);

  //Pinos do display
  pinMode(SDA_display, OUTPUT);
  pinMode(SCL_display, OUTPUT);

  setupDisplay();           //Inicializa e configura o display

  //Espera 1 segundo 
  delay(1000);
}

void setupDisplay()
{
  lcd.clear();         // Limpa o display
  lcd.init();         // Inicializa o display
  lcd.backlight();   // Ativa a iluminacao

  delay(100); 
}

void loop() 
{
  //Interagindo com o usuario pelo display
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Testando delays");
  lcd.setCursor(0,1);
  lcd.print("   Variados");
  delay(1000);
   
  // Tempo que o esp fica ligado, ou seja ...
  // ... tempo que o codigo fica rodando no void loop
  uint32_t  cronometro = millis();

  // Imprimindo os dados no display ...
  // ... caso o tempo de intervalo tiver sido alcançado pelo cronometro
  if(cronometro - ultimaMedicaoSENSOR > (intervaloMedicaoSENSOR * 1000) || ultimaMedicaoSENSOR == 0)
  {
    // Sensor JSN-R04T ira coletar dados
    readSensor();
    
    ultimaMedicaoSENSOR = cronometro;
  }
  
  // Envia os dados para o servidor broker, usando o protocolo MQTT ...
  // ... caso o tempo de intervalo tiver sido alcançado pelo cronometro
  if(cronometro - ultimoEnvioMQTT > (intervaloEnvioMQTT * 60000) || ultimoEnvioMQTT == 0)
  {
    // Publicando no servidor MQTT
    publishMQTT();
    
    ultimoEnvioMQTT = cronometro;
  }

  delay(1000);
}

void readSensor()
{
  //Interagindo com o usuario pelo display
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Coletando dados");
  lcd.setCursor(0,1);
  lcd.print("  pelo sensor");

  delay(1000);
}

void publishMQTT()
{
  //Interagindo com o usuario pelo display
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print(" Enviando dados");
  lcd.setCursor(0,1);
  lcd.print("  para o broker");
  
  delay(1000);
}
