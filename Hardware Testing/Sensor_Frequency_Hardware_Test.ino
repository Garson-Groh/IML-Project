void setup() {
  // Set Digital Pin 9 (PB1 / OC1A) as an OUTPUT
  pinMode(9, OUTPUT);

  // Stop Timer1 while configuring
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1  = 0;

  // Configure Pin 9 (OC1A) to toggle automatically
  TCCR1A |= (1 << COM1A0);

  // Set CTC (Clear Timer on Compare Match) mode
  TCCR1B |= (1 << WGM12);

  // Set prescaler to 1
  TCCR1B |= (1 << CS10);

  // Formula: output frequency = 16,000,000 / (2 * (OCR1A + 1))
  OCR1A = 3; 
}

void loop() {
}
