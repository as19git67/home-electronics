// GpsService (Dienst-ID 6) nach definitions-open-mower, für den ZED-F9P am Pi.
// Verhält sich wie der GpsService der v2-Firmware: Position (lat, lon, Höhe
// über NN), Genauigkeiten, RTK-Status, Geschwindigkeit ENU; RTCM vom
// NTRIP-Client geht zum Empfänger.
#pragma once

#include <GpsServiceBase.hpp>
#include <atomic>
#include <thread>

#include "port.hpp"
#include "ubx.hpp"

class GpsService : public GpsServiceBase {
 public:
  GpsService(uint16_t id, Port& port) : GpsServiceBase(id), port_(port) {}
  ~GpsService() override;

  // Startet das Lesen vom Empfänger, schon bevor ROS den Dienst übernimmt.
  bool StartReader(uint32_t baudrate);

  // Für Tests und Statusausgabe
  const ubx::Parser& parser() const { return parser_; }

 protected:
  bool OnStart() override;
  void OnRTCMChanged(const uint8_t* new_value, uint32_t length) override;

 private:
  void ReaderLoop();
  void Publish(const ubx::NavPvt& pvt);

  Port& port_;
  ubx::Parser parser_;
  std::thread reader_;
  std::atomic<bool> stop_{false};
};
