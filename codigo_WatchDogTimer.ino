
hw_timer_t *timer = NULL;                          //faz o controle do temporizador (interrupção por tempo)

void setup() 
{
    Serial.begin(115200);
    Serial.println("running setup");
    delay(500);  

    configureWatchdog();
}

void loop()
{   
}

void  resetModule() 
{  
  //função que o temporizador irá chamar, para reiniciar o ESP32                   
  ets_printf("(watchdog) reiniciar\n");            //imprime no log
  esp_restart();                                   //reinicia o chip
}

void configureWatchdog()
{      
  //função que configura o temporizador                                      
  timer = timerBegin(0, 80, true);                 //timerID 0, div 80                                            
  timerAttachInterrupt(timer, &resetModule, true); //timer, callback, interrupção de borda                                                     
  timerAlarmWrite(timer, 5000000, true);           //timer, tempo (us), repetição
  timerAlarmEnable(timer);                         //habilita a interrupção //enable interrupt
}
