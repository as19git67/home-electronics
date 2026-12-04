# Pinbelegung Motoren, Hauptplatine

Erzeugt von `tools/pin_swap.py` (nicht von Hand ändern). Die Pins sind gegenüber
der ursprünglichen Belegung getauscht, damit die Platine vollständig routbar wird. Die
Firmware muss diese Tabelle übernehmen. Reihenfolge je Spalte: Phase A B C,
Hall H1 H2 H3, Strom IA IB IC.

| Motor | PWM (INHA INHB INHC) | Hall (H1 H2 H3) | Strom (IA IB IC) | nFAULT |
|---|---|---|---|---|
| M1 Mähmotor | TIM8: PC7 PB6 PB9 | TIM3: PB4 PB0 PB5 | PA7 PB13 PC3 | PD2 |
| M2 Rad links | TIM20: PC8 PC2 PB2 | TIM5: PA0 PA2 PA1 | PB12 PA6 PA3 | PC13 |
| M3 Rad rechts | TIM1: PA8 PA9 PA10 | TIM2: PB10 PB3 PA15 | PB1 PC0 PC1 | PC12 |
