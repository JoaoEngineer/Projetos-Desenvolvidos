
// ========================================{ BIBLIOTECAS }=============================================

#include <LiquidCrystal_I2C.h> // Biblioteca para uso do display
#include <Wire.h>             // Biblioteca para uso de rotinas de comunicao I2C

// ========================================{ CONSTANTES }==============================================

// Definindo uma constante para a velocidade de comunicação do serial
const int BAUD_RATE = 115200;

// Pinos do ESP
// Jumpers cinzas (conectando display)
#define SDA_display 21  // Pino D21 do ESP 
#define SCL_display 22  // Pino D22 do ESP

// ======================================{ CONFIGs PRÉ SETUP }============================================

// Objeto lcd que recebe como parametros o endereco I2C e ...
// ... O numero de colunas e linhas do display
LiquidCrystal_I2C lcd(0x27, 16, 2);

// ========================================={ DEEP SLEEP }===============================================

// Deep Sleep com despertar por timer
void DeepSleep()
{
  esp_sleep_enable_timer_wakeup(3 * 1000);

  lcd.setCursor(0,0);
  lcd.print("Shhhhh..."); 
  lcd.setCursor(0,1);
  lcd.print("Estou a mimir");
  
  delay(1000);

  esp_deep_sleep_start(); //força o ESP32 entrar em modo SLEEP
}

// Deep Sleep com despertador por botaoexterno
/*
void DeepSleep()
{
  lcd.setCursor(0,0);  // A distancia sera imprimida na segunda linha do display
  lcd.print("Shhhhh..."); 
  lcd.setCursor(0,1);
  lcd.print("Estou a mimir");
  delay(1000);
  esp_deep_sleep_start(); //força o ESP32 entrar em modo SLEEP 
}
*/

// ==========================================={ DISPLAY }=================================================

void setupDisplay()
{
  lcd.clear();         // Limpa o display
  lcd.init();         // Inicializa o display
  lcd.backlight();   // Ativa a iluminacao

  delay(100); 
}

// ======================================{ SENSOR JSN-SR04T }==============================================

/*void readSensor()
{
}
*/

// ========================================{ PUBLISH DATA }================================================

/*void PublishData()
{
}
*/

// ====================================={ FUNCOES PRINCIPAIS }============================================

void setup() 
{
  Serial.begin(BAUD_RATE);
   
  //Pinos do display
  pinMode(SDA_display, OUTPUT);
  pinMode(SCL_display, OUTPUT);

  setupDisplay(); //Inicializa e configura o display

  DeepSleep();

  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Acordei!!!"); 
  
  // Configurando o modo de despertar do deep sleep ...
  // ... atraves de um BOTAO EXTERNO
  // esp_sleep_enable_ext0_wakeup(GPIO_NUM_4, 1); // 1 --> HIGH 

  //Espera 2 segundos e limpamos o display
  delay(1000);
}

void loop() 
{    
  // Sensor faz a leitura dos dados para calculo da distancia
  //readSensor();

  // Publicando os dados de distancia registrados, no display e no servidor MQTT 
  //PublishData();

  delay(1400);
}
