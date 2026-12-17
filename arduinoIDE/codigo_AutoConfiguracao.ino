
// ========================================{ BIBLIOTECAS }=============================================

#include <LiquidCrystal_I2C.h> // Biblioteca para uso do display
#include <Wire.h>             // Biblioteca para uso de rotinas de comunicao I2C

// ========================================{ CONSTANTES }==============================================

// Definindo uma constante para a velocidade de comunicação do serial
const int BAUD_RATE = 115200;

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

// Constante de distancia minima para que a medicao seja considerado um evento critico (em cm)
#define DIST_CRITICO 7

// ======================================{ VARIÁVEIS GLOBAIS }===========================================

// Definindo constantes para manipulacao dos tempos de delay para funcoes display [USUARIO TROCAR AQUI DE ACORDO COM SUAS PREF]
uint32_t intervaloMedicaoSENSOR = 10;        // Tempo que ocorre cada medição pelo sensor JSN-R04T (em segundos) 
uint32_t  ultimaMedicaoSENSOR;              // Registra o ultimo instante em que o sensor JSN-R04T fez sua medição
 
//int KeyPermissao = 1;      // KeyPermissao == 1 ---> permitido o envio de dados para o servidor MQTT e para o display
                    
float pulso;               // Armazena o tempo de duração do echo
float dist_cm, dist_aux;   // Armazena o valor da distância em centímetros  
float estouro = 0.0;       // Armazena os valores na variavel acima, para ser imprimida caso der estouro na medida
float Valores[INTERVALO];  // Armazena 5 valores da distancia para posterior calculo da media
float soma, media;         // Armazenam valores de soma dos valores medidos e de media calculada entre o valores
int qntd_medicoes = 0;     // Contador que vai incrementando 1 valor a cada loop [media = soma / QNTD_MEDICOES]

// ======================================{ CONFIGs PRÉ SETUP }============================================

// Objeto LCD que recebe como parametros o endereco i2c e ...
// ... O numero de colunas e linhas do display
LiquidCrystal_I2C lcd(0x27, 16, 2);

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

  lcd.setCursor(0,0);   // Primeira linha do display
  // Imprimindo no display a distancia obtida e, caso der estouro, eh imprimido uma mensagem de ESTOURO
  if ((dist_cm < dist_MIN) || (dist_cm > dist_MAX))
  {
    lcd.print("Dist.: ");
    lcd.print("ESTOURO");   // Houve um ESTOURO (distancia menor que a minima permitida e maior que a maxima permitida) 
  }    
  else
  {
    lcd.print("Dist.: ");
    lcd.print(dist_cm);  // Nao houve ESTOURO, imprimindo a distancia
    lcd.print(" cm ");
  }

  //Imprimindo no display a media calculada entre 10 valores de distancia
  lcd.setCursor(0,1);   // Segunda linha do display 
  lcd.print("Media: ");
  lcd.print(media);    // Imprimindo a media dos últimos 10 valores de dist
  lcd.print(" cm ");

  delay(1000);
}

 // ======================================={ SENSOR JSN-SR04T }===============================================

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
   
  dist_cm = pulso/58.82;       //Valor da distância (em centímetros)  
}

// ========================================{ AUTO CONFIGURACAO }============================================

void calculaMedia()
{
  qntd_medicoes++;

  if(qntd_medicoes > INTERVALO)
  {
    qntd_medicoes = INTERVALO;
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

void DeteccaoEventoCritico()
{
  // Comparando a ultima distancia obtida com a ultima media calculada
  if ((dist_cm - media > DIST_CRITICO) || (media - dist_cm > DIST_CRITICO))
  {
    // Evento crítico detectado!!!!!!
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Verificando um");
    lcd.setCursor(0, 1);
    lcd.print("possivel erro...");
    delay(1000);
    
    // Diminuindo o tempo em que cada medicao do sensor ocorre
    intervaloMedicaoSENSOR--;

    // Erro na medicao permanece até o tempo entre cada medicao for de 10 para 5
    if(intervaloMedicaoSENSOR == 0)
    {
      // Enquanto o evento critico permanecer ...
      while((dist_cm - media > DIST_CRITICO) || (media - dist_cm > DIST_CRITICO))
      {
        // ... Sera exibido um aviso de erro na medicao do sensor  e ...
        lcd.clear();
        lcd.setCursor(0, 0);
        lcd.print(" ALGUM PROBLEMA");
        lcd.setCursor(0, 1);
        lcd.print(" FOI DETECTADO!");

        readSensor();
        delay(2000);
      }

      // ... Volta ao normal o tempo em que cada medida do sensor ocorre (10 segundos)
      intervaloMedicaoSENSOR = 10;
    }
  }
  // Erro na medicao nao permanece, entao ...
  else
  {
    // ... Volta ao normal o tempo em que cada medida do sensor ocorre (10 segundos)
    intervaloMedicaoSENSOR = 10;

    // FOI PERMITIDO.....:
    
    // Imprimir dados no display
    // Distancia e Media
    showDataOnDisplay();
  
    // ... Publicar dados no servidor MQTT
    // publishMQTT();
  }
}

void AutoConfig()
{
  // Se a distancia medida pelo sensor for menor que a maxima E maior que a minima, NAO HOUVE UM ESTOURO
  // Entao esta permitido calcula a media com esse valor de distancia
  if ((dist_cm > dist_MIN) && (dist_cm < dist_MAX))
  {
    // Faz o calculo da media dos ultimos 10 valores obtidos de distancia
    calculaMedia();
  }

  // Apos 10 medicoes ja serem obtidas pelo sensor ...
  if (qntd_medicoes == INTERVALO)
  {
    // ... Começara a deteccao de evento critico (comparacao de medida com a media)
    DeteccaoEventoCritico();
  }
}

// ======================================{ FUNCOES PRINCIPAIS }=============================================

void setup() 
{
  // Configurando velocidade de banda para comunicação serial
  Serial.begin(BAUD_RATE);

  setupDisplay();           //Inicializa e configura o display

  setupSensor();            //Configura pinos digitais do sensor

  delay(100);
}

void loop() 
{
  // Tempo que o esp fica ligado, ou seja ...
  // ... tempo que o codigo fica rodando no void loop
  uint32_t  cronometro = millis();

  // Sensor nao obtera valores enquanto o tempo de intervalo de medicao nao for alcançado pelo cronometro
  if(cronometro - ultimaMedicaoSENSOR > (intervaloMedicaoSENSOR * 1000) || ultimaMedicaoSENSOR == 0)
  {
    // Faz o calculo da distancia entre o sensor e uma superficie ...
    // ... Apos ele fazer a leitura do tempo e da veloc de ida das ondas ultrassonicas
    readSensor();

    ultimaMedicaoSENSOR = cronometro;
  }

  // Calcula Media entre as 10 ultimas medicoes, ...
  // Faz a detecção de um possivel evento critico e ...
  // ... toma algumas decisões se for detectado
  AutoConfig();
  
  // Antes das 10 ja serem obtidas pelo sensor ...
  if (qntd_medicoes < INTERVALO)
  {
    // ... os dados de distancia e media ja estarao sendo postados no display
    // Mas sem a verificacao de evento critico
    showDataOnDisplay();
  }

  delay(1000);
}
