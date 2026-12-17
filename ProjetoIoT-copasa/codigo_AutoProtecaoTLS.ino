
// ========================================{ BIBLIOTECAS }=============================================

#include "WiFiClientSecure.h"    // Biblioteca para envio de dados de forma segura pelo WiFi
#include <PubSubClient.h>       // Biblioteca para comunicação MQTT
#include <LiquidCrystal_I2C.h> // Biblioteca para uso do display
#include <Wire.h>             // Biblioteca para uso de rotinas de comunicao I2C

// ========================================{ CONSTANTES }==============================================

// Definindo uma constante para a velocidade de comunicação do serial
const int BAUD_RATE = 115200;

// Definindo constantes de configuracao para comunicacao MQTT
#define MQTT_SERVER "150.164.102.217"               //Endereço do Servidor MQTT que iremos utilizar
const int MQTT_PORT = 8883;                         //Porta para o server MQTT que iremos utilizar
#define TOPIC_ID "IDENTIFICACAO"                    //Nome do tópico de identificação ao enviar os dados
#define TOPIC_DIST "DISTANCIA"                      //Nome do tópico DISTANCIA ao enviar os dados
const String QUICK_START = "COPASA";                //ID "padrão" utilizada para conectar
const String DEVICE_ID = " MEDIDOR DE NIVEL";       //ID único
const String CLIENT_ID =  QUICK_START + DEVICE_ID;  //ID FINAL
const char * MQTT_USER = "lite";                    //Usuário criado no servidor
const char * MQTT_PASS = "lite123";                 //Senha respectiva ao usuário criado no servidor

// Definindo constantes para transmissao de dados pelo WIFI
const char* ssid       = "WIFI-LITE";   // Nome da rede WIFI 
const char* password   = "LITE@IOT";   // Senha da rede WIFI

// Definindo constantes para os pinos do ESP
// Jumpers brancos (conectando modulo do sensor)
#define trig 18         // Pino D18 do ESP
#define echo 19         // Pino D19 do ESP
// Jumpers cinzas (conectando display)
#define SDA_display 21  // Pino D21 do ESP 
#define SCL_display 22  // Pino D22 do ESP

// Definindo constantes de  distancia minima e maxima ...
// ... o sensor ultrassonico consegue medir
#define dist_MIN 20 
#define dist_MAX 150

// Constante de tamanho maximo do vetor que guardara os valores obtidos
#define INTERVALO 10

// ======================================{ CERTIFICADO }===========================================

const char * MQTT_CA = \
"-----BEGIN CERTIFICATE-----\n" \
"MIID7zCCAtegAwIBAgIUDRfn/o3LYvLwBHQdOv+YWOGhPoEwDQYJKoZIhvcNAQEL\n" \
"BQAwgYYxCzAJBgNVBAYTAkJSMQswCQYDVQQIDAJNRzEOMAwGA1UEBwwFVEVTVEUx\n" \
"DjAMBgNVBAoMBVRFU1RFMQ4wDAYDVQQLDAVURVNURTEYMBYGA1UEAwwPMTUwLjE2\n" \
"NC4xMDIuMjE3MSAwHgYJKoZIhvcNAQkBFhF0ZXN0ZV90QHRlc3RlLmNvbTAeFw0y\n" \
"MjA5MDgxODEwMDJaFw0yNzA5MDgxODEwMDJaMIGGMQswCQYDVQQGEwJCUjELMAkG\n" \
"A1UECAwCTUcxDjAMBgNVBAcMBVRFU1RFMQ4wDAYDVQQKDAVURVNURTEOMAwGA1UE\n" \
"CwwFVEVTVEUxGDAWBgNVBAMMDzE1MC4xNjQuMTAyLjIxNzEgMB4GCSqGSIb3DQEJ\n" \
"ARYRdGVzdGVfdEB0ZXN0ZS5jb20wggEiMA0GCSqGSIb3DQEBAQUAA4IBDwAwggEK\n" \
"AoIBAQCvrK874jSNCWXkg8klqEVSXMy0+o1CjudmKCQjrXZa9P4IPpzUMvkajn9E\n" \
"QuKGq1YFg8qJ7+nxWov5qadrJ0ZHA7XEa6ZxxraveymI/nTjxSZjqk0oz/6aunP6\n" \
"Ux2lJ1MreqKNJ87AiQ+mMaJlckNlpKn8N931mx7atVGnvJswpS7q1ZNkbxRm8xWf\n" \
"I2ISwVp04G8SY1zVwxiEZ7MPU3TnUAQiWWqX9C99qXpnqR1YnXpJQLBt1wISMeQW\n" \
"2YmFNzAjEnI25Vc4fgimwn3QDTVCSHJZjw65MrrzaXCBBjhUJoODH90qRNl8p1p0\n" \
"wS1JQEH7VvC+umwJGIuLojnPdKVfAgMBAAGjUzBRMB0GA1UdDgQWBBSrx0F5tFaZ\n" \
"rqlXpe/Ikr2Oe6RcFjAfBgNVHSMEGDAWgBSrx0F5tFaZrqlXpe/Ikr2Oe6RcFjAP\n" \
"BgNVHRMBAf8EBTADAQH/MA0GCSqGSIb3DQEBCwUAA4IBAQBoK+RE38iZM2Hg4y96\n" \
"0ZaXRgXeGVic8Sw5hfP0FprPFvKoHxXVRSePzPUkz6lvYs+vZd5UuP9kuAlROqvm\n" \
"7QQ0OIesh8JFirxeiZmNX/+BdIiqpBZU4nAxzzAplryzKSNuG0j5Dv4mH3ztlF42\n" \
"EBc8RdIW7TuBMoKxfI9+WvLHr7Fick0UeAyK3OElKAcHGy9HTQjhVB/EchsxlB20\n" \
"8hHqOvzYmLd/FqX38oIUi4KAlxnar5snM1npfURj1vYg++SFz+FiWgM6s/jjkF3w\n" \
"mIcLmt8VInZE+A9/V4roxrGH/uP9EQuRi1wnpcTtbAHMFJBgJvRcfvIvtsbJqDiS\n" \
"oXnp\n" \
"-----END CERTIFICATE-----";

// ======================================{ VARIÁVEIS GLOBAIS }===========================================

float pulso;               // Armazena o tempo de duração do echo
float dist_cm;             // Armazena o valor da distância em centímetros  
float estouro = 0.0;       // Armazena os valores na variavel acima, para ser imprimida caso der estouro na medida
float Valores[INTERVALO];  // Armazena 5 valores da distancia para posterior calculo da media
float soma, media;         // Armazenam valores de soma dos valores medidos e de media calculada entre o valores
int qntd_medicoes = 0;     // Contador que vai incrementando 1 valor a cada loop [media = soma / QNTD_MEDICOES]

// ======================================{ CONFIGs PRÉ SETUP }============================================

// Objeto LCD que recebe como parametros o endereco i2c e ...
// ... O numero de colunas e linhas do display
LiquidCrystal_I2C lcd(0x27, 16, 2);

WiFiClientSecure client;          //Cliente WiFi que o MQTT irá utilizar para se conectar
PubSubClient mqtt_client(client); //Cliente MQTT, passamos a url do server, a porta e o cliente

// ======================================{ FUNÇÕES PRINCIPAIS }=============================================

void setup() 
{
  // Configurando velocidade de banda para comunicação serial
  Serial.begin(BAUD_RATE);

  setupDisplay();           //Inicializa e configura o display

  setupSensor();            //Configura pinos digitais do sensor
  
  setupWiFi();              //Conecta à rede WIFI
  
  connectMQTTServer();      //Conecta ao servidor MQTT

  delay(100);
}

void loop() 
{
  
  // Faz o calculo da distancia entre o sensor e uma superficie ...
  // ... Apos ele fazer a leitura do tempo e da veloc de ida das ondas ultrassonicas
  readSensor();
    
  // Faz o calculo da media dos ultimos 10 valores obtidos de distancia
  calculaMedia();

  // IMPRIMINDO OS DADOS NO DISPLAY:
  // ... DISTANCIA E MEDIA
  showDataOnDisplay();

  // Publicando os dados no servidor MQTT
  publishMQTT();
    
  delay(1500);
}

// ========================================{ SENSOR JSN-SR04T }=============================================

void setupSensor()
{
  //Pinos do modulo do sensor   
  pinMode(trig, OUTPUT);
  pinMode(echo, INPUT);     //Pino de echo será entrada digital
  
  digitalWrite(trig, LOW);  //Saída trigger inicia em nível baixo
}

void readSensor()
{
  digitalWrite(trig, HIGH);  //Pulso de trigger em nível alto
  delayMicroseconds(10);     //duração de 100 micro segundos
  digitalWrite(trig, LOW);   //Pulso de trigge em nível baixo

  pulso = pulseIn(echo, HIGH, 200000); //Mede o tempo em que o pino de echo fica em nível alto
   
  dist_cm = pulso/58.82;       //Valor da distância em centímetros)  

  // Se a distancia medida pelo sensor for maior que a maxima e menor que minima capaz de ser medida por ele ...
  // ... Houve um ESTOURO
  if ((dist_cm < dist_MIN) || (dist_cm > dist_MAX))
  {
    dist_cm = estouro;
  }    
  else
  {
    estouro = dist_cm;
  } 
}

void calculaMedia()
{
  qntd_medicoes++;

  if(qntd_medicoes > INTERVALO)
  {
    qntd_medicoes = 10;
  }
  
  // Armazenando 10 valores de distancia no vetor
  Valores[0] = Valores[1];
  Valores[1] = Valores[2];
  Valores[2] = Valores[3];
  Valores[3] = Valores[4];
  Valores[4] = Valores[5];
  Valores[5] = Valores[6];
  Valores[6] = Valores[7];
  Valores[7] = Valores[8];
  Valores[8] = Valores[9];
  Valores[9] = dist_cm;
    
  for(int i = 0; i < INTERVALO; i++)
  {
    // somando as distancias contidas no display
    soma += Valores[i];
  }
  // Calculando a media de 10 valores de distancia armazenadas
  media = soma/qntd_medicoes;
  soma = 0.0;
}

// ============================================{ DISPLAY }==================================================

void setupDisplay()
{
  //Pinos do display
  pinMode(SDA_display, OUTPUT);
  pinMode(SCL_display, OUTPUT);
  
  lcd.clear();         // Limpa o display
  lcd.init();         // Inicializa o display
  lcd.backlight();   // Ativa a iluminacao

  delay(100); 
}

void showDataOnDisplay()
{
  lcd.clear();
  
  //Imprimindo no display a distancia obtida e, caso der estouro, eh imprimido o valor anterior
  lcd.setCursor(0,0);   // A distancia sera imprimida na primeira linha do display 
  lcd.print("Dista: ");
  lcd.print(dist_cm);  
  lcd.print(" cm ");

  //Imprimindo no display a media calculada entre 10 valores de distancia
  lcd.setCursor(0,1);   // A media sera imprimida na segunda linha do display 
  lcd.print("Media: ");
  lcd.print(media);  
  lcd.print(" cm ");

  delay(1000);
}

// ============================================={ WIFI }====================================================

void setupWiFi()
{ 
  // Iniciando a conexão do esp em uma rede wifi
  lcd.setCursor(0,0);
  lcd.print("Conectando ao");
  lcd.setCursor(0,1);
  lcd.print(ssid);
  lcd.print(" ...");
  delay(2000);

  // Especificando e incializando uma rede wifi
  WiFi.begin(ssid, password);

  /*
  // Se o status de conexao wifi responde com uma conexao estavel ...
  if (WiFi.status() == WL_CONNECTED) 
  {
    // ... Entao houve exito na conexao da rede wifi e mostra no display
    lcd.clear();
    lcd.setCursor(0,0);
    lcd.print("  CONECTADO!");
    delay(2000);
  }
  // ... Senao ...
  else
  {
    // ... Tenta novamente a conexao
    setupWiFi();
  }
  */
}

// ============================================={ MQTT }====================================================

void connectMQTTServer() 
{
  // Configurando os certificados e chaves {Root CA certificado}
  client.setCACert(MQTT_CA);

  mqtt_client.setServer(MQTT_SERVER, MQTT_PORT);
  
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Conectando ao");
  lcd.setCursor(0,1);
  lcd.print("servidor MQTT... ");
  delay(2000);
  
  // Conecta ao id do client definido previamente
  if (mqtt_client.connect(CLIENT_ID.c_str(),MQTT_USER, MQTT_PASS)) 
  {
    //Se a conexão foi bem sucedida ...
    lcd.clear();
    lcd.setCursor(0,0);
    lcd.print("  CONECTADO !!");
    delay(2000);
  } 
  else 
  {
    //Se ocorreu algum erro ...
    lcd.print("NAO CONECTADO !");
    delay(3000);
  }
}

void publishMQTT()
{
  lcd.clear();
  lcd.setCursor(0,0);
  lcd.print("Enviando dados");
  lcd.setCursor(0,1);
  lcd.print("ao servidor MQTT");
  delay(2000);
  
  //Se houve uma desconexão do server MQTT ...
  if(!mqtt_client.connected())
  {
    // ... Volta para se conectar novamente nele
    connectMQTTServer();
  }

  // Convertendo os dados manipulados em strings ...
  // ... Para serem postados no servidor MQTT
  String data_media = String(media);

  // Publicando no tópico a media como forma de distancia (por conta de sua alta precisao)
  // ... onde o servidor espera para receber 
  mqtt_client.publish(TOPIC_DIST, data_media.c_str());
}
