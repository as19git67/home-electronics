// Pinbelegung der Hauptplatine (hauptplatine_mp2759) für die Firmware.
//
// Quelle: projects/minimo/hauptplatine.py (Zuordnung "sig") und für die
// Motoren docs/pinbelegung-mp2759.md (Pins dort nach dem Layout getauscht).
// tools/check_pins.py vergleicht diese Datei in der CI mit beiden Quellen;
// wer hier etwas ändert, muss die Hardware mitändern.
//
// Die Datei ist bewusst frei von Herstellerheadern, damit Logik und Tests
// auch auf dem PC übersetzen (siehe test/).
#pragma once

#include <cstdint>

namespace board {

struct Pin {
  char port;  // 'A' ... 'G'
  uint8_t n;  // 0 ... 15
};

constexpr bool operator==(Pin a, Pin b) { return a.port == b.port && a.n == b.n; }

// Ein Motorkanal (DRV8316CT im 3x-PWM-Modus): drei High-Side-Eingänge
// INHA/B/C an einem Advanced-Timer, drei Hall-Eingänge an einem
// Allzweck-Timer (XOR-Eingang), drei Strommessausgänge an ADC-Pins.
struct Motor {
  const char* name;
  const char* pwm_timer;
  Pin pwm[3];  // INHA INHB INHC
  const char* hall_timer;
  Pin hall[3];  // H1 H2 H3
  Pin current[3];  // IA IB IC
  Pin nfault;
};

// Motoren laut docs/pinbelegung-mp2759.md
constexpr Motor kMower{"M1 Mähmotor", "TIM8", {{'C', 7}, {'B', 6}, {'B', 9}},
                       "TIM3", {{'B', 4}, {'B', 0}, {'B', 5}},
                       {{'A', 7}, {'B', 13}, {'C', 3}}, {'D', 2}};
constexpr Motor kWheelLeft{"M2 Rad links", "TIM20", {{'C', 8}, {'C', 2}, {'B', 2}},
                           "TIM5", {{'A', 0}, {'A', 2}, {'A', 1}},
                           {{'B', 12}, {'A', 6}, {'A', 3}}, {'C', 13}};
constexpr Motor kWheelRight{"M3 Rad rechts", "TIM1", {{'A', 8}, {'A', 9}, {'A', 10}},
                            "TIM2", {{'B', 10}, {'B', 3}, {'A', 15}},
                            {{'B', 1}, {'C', 0}, {'C', 1}}, {'C', 12}};
constexpr const Motor* kMotors[3]{&kMower, &kWheelLeft, &kWheelRight};

// Gemeinsame Treibersignale (alle drei DRV8316)
constexpr Pin kDrvEnable{'B', 7};    // DRV_EN, 100k nach GND
constexpr Pin kDrvNSleep{'C', 10};   // DRV_nSLEEP, 100k nach GND
constexpr Pin kDrvOffSet{'C', 11};   // DRVOFF_MCU, High = Endstufen aus (über BAT54)
constexpr Pin kDrvOffRead{'D', 0};   // DRVOFF lesen (auch Stopptaste und externer Not-Aus)

// Akku und Ladekontakte (Analog)
constexpr Pin kBatVoltage{'B', 14};
constexpr Pin kBatNtc{'B', 15};
constexpr Pin kBatId{'B', 11};
constexpr Pin kDockVoltage{'D', 13};  // ADC3_IN10

// Lader MP2759A
constexpr Pin kChgNAcok{'D', 3};    // Open-Drain, interner Pull-up
constexpr Pin kChgStat{'D', 4};     // Open-Drain, interner Pull-up
constexpr Pin kChgOff{'D', 10};     // High = Laden aus (2N7002 an VLIM)
constexpr Pin kChgCurrent{'C', 4};  // ADC2_IN5, INA181A3 am 5-mOhm-Shunt

// IMU LSM6DS3TR-C an SPI4
constexpr Pin kImuSck{'E', 12};
constexpr Pin kImuMiso{'E', 13};
constexpr Pin kImuMosi{'E', 14};
constexpr Pin kImuCs{'E', 11};
constexpr Pin kImuInt1{'E', 7};
constexpr Pin kImuInt2{'E', 9};

// Raspberry Pi
constexpr Pin kPiUartTx{'E', 0};       // USART1 TX -> Pi GPIO5 (UART3 RX)
constexpr Pin kPiUartRx{'E', 1};       // USART1 RX <- Pi GPIO4 (UART3 TX)
constexpr Pin kPi5vOff{'D', 14};       // High = 5-V-Wandler aus (Pi und Nav-Platine)
constexpr Pin kPi5vGood{'E', 15};      // Power-Good des 5-V-Wandlers
constexpr Pin kPiShutdownReq{'D', 15}; // -> Pi GPIO6 (gpio-shutdown)
constexpr Pin kPiAlive{'D', 9};        // <- Pi GPIO26 (gpio-poweroff)

// Ein/Aus
constexpr Pin kPowerHold{'D', 5};    // High = Selbsthaltung
constexpr Pin kPowerButton{'D', 6};  // High = gedrückt

// Folientastatur (Teiler 100k/22k, High = gedrückt; LEDs über 47R, High = an).
// Reihenfolge wie keypad::Key: Power, Start, OK, Kalender, Home
constexpr Pin kKeyStart{'D', 1};
constexpr Pin kKeyOk{'F', 0};
constexpr Pin kKeyCalendar{'C', 14};
constexpr Pin kKeyHome{'C', 15};
constexpr Pin kLedPower{'D', 7};
constexpr Pin kLedStart{'D', 8};
constexpr Pin kLedOk{'D', 11};
constexpr Pin kLedCalendar{'F', 9};
constexpr Pin kLedHome{'F', 10};

// Sensoren, Summer
constexpr Pin kHallStop{'E', 2};  // Low = Magnet (Stopptaste)
// Haube: Hall-Schalter der Nav-Platine (J10 Pin 3), High = Magnet weg
// (Haube angehoben oder verschoben, Kabel ab). PE4..PE6 frei.
constexpr Pin kHallLift[1]{{'E', 3}};
constexpr Pin kRain{'E', 10};    // ADC3_IN14
constexpr Pin kBuzzer{'D', 12};  // TIM4_CH1

// USB, Status
constexpr Pin kUsbDm{'A', 11};
constexpr Pin kUsbDp{'A', 12};
constexpr Pin kUsbVbus{'E', 8};
constexpr Pin kLed{'F', 1};

}  // namespace board
