#include "gps_service.hpp"

#include <cstdio>

GpsService::~GpsService() {
  stop_ = true;
  if (reader_.joinable()) reader_.join();
}

bool GpsService::StartReader(uint32_t baudrate) {
  if (!port_.open(baudrate)) return false;
  parser_.on_pvt = [this](const ubx::NavPvt& pvt) { Publish(pvt); };
  reader_ = std::thread([this] { ReaderLoop(); });
  return true;
}

bool GpsService::OnStart() {
  if (Protocol.value != ProtocolType::UBX) {
    std::fprintf(stderr, "GpsService: nur UBX wird unterstützt (OM_GPS_PROTOCOL=UBX)\n");
    return false;
  }
  // Uart wählt bei der v2-Firmware die Schnittstelle des Mainboards; hier
  // legt die Kommandozeile die Schnittstelle fest, der Wert wird ignoriert.
  if (Baudrate.value != port_.baudrate()) {
    std::printf("GpsService: Baudrate %u -> %u\n", port_.baudrate(), Baudrate.value);
    if (!port_.open(Baudrate.value)) return false;
  }
  return true;
}

void GpsService::OnRTCMChanged(const uint8_t* new_value, uint32_t length) {
  if (!port_.write(new_value, length)) {
    std::fprintf(stderr, "GpsService: RTCM konnte nicht geschrieben werden\n");
  }
}

void GpsService::ReaderLoop() {
  uint8_t buf[512];
  while (!stop_) {
    const ssize_t n = port_.read(buf, sizeof(buf));
    if (n > 0) parser_.feed(buf, static_cast<size_t>(n));
  }
}

void GpsService::Publish(const ubx::NavPvt& pvt) {
  // Wie die v2-Firmware: ohne gültigen Fix nichts senden
  if (!IsRunning() || !pvt.gnss_fix_ok || pvt.invalid_llh) return;

  StartTransaction();
  const double position[3] = {pvt.lat_deg, pvt.lon_deg, pvt.height_msl_m};
  SendPosition(position, 3);
  SendPositionHorizontalAccuracy(pvt.h_acc_m);
  SendPositionVerticalAccuracy(pvt.v_acc_m);
  if (pvt.rtk == ubx::Rtk::kFix) {
    SendFixType("FIX", 3);
  } else if (pvt.rtk == ubx::Rtk::kFloat) {
    SendFixType("FLOAT", 5);
  }
  const double vel_enu[3] = {pvt.vel_e, pvt.vel_n, -pvt.vel_d};
  SendMotionVectorENU(vel_enu, 3);
  CommitTransaction();
}
