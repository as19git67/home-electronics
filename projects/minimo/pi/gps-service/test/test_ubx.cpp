// Tests der UBX-Auswertung ohne Hardware.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "ubx.hpp"

namespace {

int failures = 0;

#define CHECK(cond)                                              \
  do {                                                           \
    if (!(cond)) {                                               \
      std::printf("FEHLER %s:%d: %s\n", __FILE__, __LINE__, #cond); \
      failures++;                                                \
    }                                                            \
  } while (0)

bool near(double a, double b, double eps = 1e-9) { return std::fabs(a - b) < eps; }

template <typename T>
void put(std::vector<uint8_t>& p, size_t off, T v) {
  std::memcpy(p.data() + off, &v, sizeof(T));
}

// NAV-PVT wie vom F9P mit RTK-Fix in Süddeutschland
std::vector<uint8_t> pvt_payload(uint8_t flags, uint16_t flags3 = 0) {
  std::vector<uint8_t> p(ubx::kPvtLen, 0);
  put<uint32_t>(p, 0, 123456);
  p[20] = 3;  // 3D
  p[21] = flags;
  p[23] = 27;
  put<int32_t>(p, 24, 113456789);   // lon 11.3456789
  put<int32_t>(p, 28, 481234567);   // lat 48.1234567
  put<int32_t>(p, 36, 512345);      // hMSL 512.345 m
  put<uint32_t>(p, 40, 14);         // hAcc 0.014 m
  put<uint32_t>(p, 44, 21);         // vAcc 0.021 m
  put<int32_t>(p, 48, 250);         // velN
  put<int32_t>(p, 52, -125);        // velE
  put<int32_t>(p, 56, 10);          // velD
  put<uint16_t>(p, 78, flags3);
  return p;
}

constexpr uint8_t kFixOk = 0x01, kDiff = 0x02, kCarrFloat = 0x40, kCarrFix = 0x80;

}  // namespace

int main() {
  std::vector<ubx::NavPvt> got;
  ubx::Parser parser;
  parser.on_pvt = [&](const ubx::NavPvt& m) { got.push_back(m); };

  // Rauschen, dann ein RTK-Fix-Rahmen byteweise
  std::vector<uint8_t> stream{0x00, 0xB5, 0x13, 0x62, 0xB5};
  auto fix = ubx::frame(ubx::kClassNav, ubx::kIdPvt, pvt_payload(kFixOk | kDiff | kCarrFix));
  stream.insert(stream.end(), fix.begin(), fix.end());
  for (uint8_t b : stream) parser.feed(&b, 1);
  CHECK(got.size() == 1);
  if (!got.empty()) {
    const auto& m = got[0];
    CHECK(m.itow_ms == 123456);
    CHECK(m.gnss_fix_ok);
    CHECK(!m.invalid_llh);
    CHECK(m.rtk == ubx::Rtk::kFix);
    CHECK(m.num_sv == 27);
    CHECK(near(m.lat_deg, 48.1234567));
    CHECK(near(m.lon_deg, 11.3456789));
    CHECK(near(m.height_msl_m, 512.345));
    CHECK(near(m.h_acc_m, 0.014));
    CHECK(near(m.v_acc_m, 0.021));
    CHECK(near(m.vel_n, 0.25));
    CHECK(near(m.vel_e, -0.125));
    CHECK(near(m.vel_d, 0.01));
  }

  // Float, ohne Korrekturdaten (diffSoln 0 -> kein RTK), ungültige Position
  auto flt = ubx::frame(ubx::kClassNav, ubx::kIdPvt, pvt_payload(kFixOk | kDiff | kCarrFloat));
  auto nodiff = ubx::frame(ubx::kClassNav, ubx::kIdPvt, pvt_payload(kFixOk | kCarrFix));
  auto bad = ubx::frame(ubx::kClassNav, ubx::kIdPvt, pvt_payload(kFixOk, 0x01));
  std::vector<uint8_t> all;
  for (auto* f : {&flt, &nodiff, &bad}) all.insert(all.end(), f->begin(), f->end());
  parser.feed(all.data(), all.size());
  CHECK(got.size() == 4);
  if (got.size() == 4) {
    CHECK(got[1].rtk == ubx::Rtk::kFloat);
    CHECK(got[2].rtk == ubx::Rtk::kNone);
    CHECK(got[3].invalid_llh);
  }

  // Falsche Prüfsumme wird verworfen, der nächste Rahmen kommt trotzdem an
  auto broken = fix;
  broken[30] ^= 0xFF;
  const uint32_t errors_before = parser.checksum_errors();
  parser.feed(broken.data(), broken.size());
  parser.feed(fix.data(), fix.size());
  CHECK(parser.checksum_errors() == errors_before + 1);
  CHECK(got.size() == 5);

  // Andere Nachrichten (z. B. NAV-STATUS) werden ignoriert
  auto other = ubx::frame(0x01, 0x03, std::vector<uint8_t>(16, 0));
  parser.feed(other.data(), other.size());
  CHECK(got.size() == 5);

  if (failures) {
    std::printf("%d Fehler\n", failures);
    return 1;
  }
  std::printf("UBX-Tests bestanden\n");
  return 0;
}
