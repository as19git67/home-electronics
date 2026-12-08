// Auswertung des UBX-Datenstroms des ZED-F9P (nur UBX-NAV-PVT).
// Eigene Implementierung nach der u-blox Interface Description, ohne
// Abhängigkeiten, damit sie auf dem PC getestet werden kann.
#pragma once

#include <cstddef>
#include <cstdint>
#include <functional>
#include <vector>

namespace ubx {

enum class Rtk : uint8_t { kNone, kFloat, kFix };

// Auf SI-Einheiten umgerechneter Inhalt einer NAV-PVT-Nachricht.
struct NavPvt {
  uint32_t itow_ms = 0;
  uint8_t fix_type = 0;     // 0 kein Fix, 2 2D, 3 3D, ...
  bool gnss_fix_ok = false;
  bool invalid_llh = false;
  Rtk rtk = Rtk::kNone;
  uint8_t num_sv = 0;
  double lat_deg = 0, lon_deg = 0, height_msl_m = 0;
  double h_acc_m = 0, v_acc_m = 0;
  double vel_n = 0, vel_e = 0, vel_d = 0;  // m/s
};

inline constexpr uint8_t kClassNav = 0x01;
inline constexpr uint8_t kIdPvt = 0x07;
inline constexpr size_t kPvtLen = 92;

// Wertet die 92 Byte Nutzdaten einer NAV-PVT-Nachricht aus.
NavPvt decode_nav_pvt(const uint8_t* p);

// Setzt UBX-Rahmen aus einem beliebig zerstückelten Bytestrom zusammen und
// prüft die Prüfsumme. Gültige NAV-PVT-Nachrichten gehen an on_pvt.
class Parser {
 public:
  std::function<void(const NavPvt&)> on_pvt;

  void feed(const uint8_t* data, size_t len);

  uint32_t frames_ok() const { return frames_ok_; }
  uint32_t checksum_errors() const { return checksum_errors_; }

 private:
  enum class State { kSync1, kSync2, kHeader, kPayload, kCkA, kCkB };
  void frame_done();

  State state_ = State::kSync1;
  uint8_t header_[4]{};
  size_t header_len_ = 0;
  std::vector<uint8_t> payload_;
  size_t expected_ = 0;
  uint8_t ck_a_ = 0, ck_b_ = 0, rx_ck_a_ = 0;
  uint32_t frames_ok_ = 0, checksum_errors_ = 0;
};

// Baut einen vollständigen UBX-Rahmen (für Tests und Konfiguration).
std::vector<uint8_t> frame(uint8_t cls, uint8_t id, const std::vector<uint8_t>& payload);

}  // namespace ubx
