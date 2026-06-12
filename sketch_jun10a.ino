const int buzzerPin = 8;
const int ledPin = 9;

bool triggerAlarm = false;
unsigned long previousMillis = 0;
const long blinkInterval = 150; 
bool alarmState = LOW;

void setup() {
  Serial.begin(9600); // Must match the 9600 in the Python script
  
  pinMode(buzzerPin, OUTPUT);
  pinMode(ledPin, OUTPUT);
}

void loop() {
  // Listen to the Python script
  if (Serial.available() > 0) {
    char signal = Serial.read();
    
    if (signal == 'Y') {
      triggerAlarm = true;
    } 
    else if (signal == 'N') {
      triggerAlarm = false;
      digitalWrite(ledPin, LOW);
      noTone(buzzerPin);
    }
  }

  // Execute the alarm pattern based on the flag
  if (triggerAlarm) {
    unsigned long currentMillis = millis();
    
    // Non-blocking blink and beep
    if (currentMillis - previousMillis >= blinkInterval) {
      previousMillis = currentMillis; 
      alarmState = !alarmState; 
      
      if (alarmState == HIGH) {
        digitalWrite(ledPin, HIGH);
        tone(buzzerPin, 1200); // 1200 Hz tone
      } else {
        digitalWrite(ledPin, LOW);
        noTone(buzzerPin); 
      }
    }
  }
}