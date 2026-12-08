#include "ubx.hpp"

#include <cstring>

namespace ubx {
namespace {

constexpr size_t kMaxPayload = 1024;

template <typename T>
T rd(const uint8_t* p) {
  T v;
  std::memcpy(&v, p, sizeof(T));  // UBX ist Little Endian wie der Pi
  return v;
}

}  // namespace

NavPvt decode_nav_pvt(const uint8_t* p) {
  NavPvt m;
  m.itow_ms = rd<uint32_t>(p + 0);
  m.fix_type = p[20];
  const uint8_t flags = p[21];
  m.gnss_fix_ok = flags & 0x01;
  const bool diff_soln = flags & 0x02;
  const uint8_t carr = (flags >> 6) & 0x03;
  m.rtk = !diff_soln ? Rtk::kNone : carr == 2 ? Rtk::kFix : carr == 1 ? Rtk::kFloat : Rtk::kNone;
  m.num_sv = p[23];
  m.lon_deg = rd<int32_t>(p + 24) * 1e-7;
  m.lat_deg = rd<int32_t>(p + 28) * 1e-7;
  m.height_msl_m = rd<int32_t>(p + 36) * 1e-3;
  m.h_acc_m = rd<uint32_t>(p + 40) * 1e-3;
  m.v_acc_m = rd<uint32_t>(p + 44) * 1e-3;
  m.vel_n = rd<int32_t>(p + 48) * 1e-3;
  m.vel_e = rd<int32_t>(p + 52) * 1e-3;
  m.vel_d = rd<int32_t>(p + 56) * 1e-3;
  m.invalid_llh = rd<uint16_t>(p + 78) & 0x01;
  return m;
}

void Parser::feed(const uint8_t* data, size_t len) {
  for (size_t i = 0; i < len; i++) {
    const uint8_t b = data[i];
    switch (state_) {
      case State::kSync1:
        if (b == 0xB5) state_ = State::kSync2;
        break;
      case State::kSync2:
        if (b == 0x62) {
          state_ = State::kHeader;
          header_len_ = 0;
          ck_a_ = ck_b_ = 0;
        } else if (b != 0xB5) {
          state_ = State::kSync1;
        }
        break;
      case State::kHeader:
        header_[header_len_++] = b;
        ck_a_ += b;
        ck_b_ += ck_a_;
        if (header_len_ == 4) {
          expected_ = header_[2] | (header_[3] << 8);
          if (expected_ > kMaxPayload) {
            state_ = State::kSync1;
            break;
          }
          payload_.clear();
          state_ = expected_ ? State::kPayload : State::kCkA;
        }
        break;
      case State::kPayload:
        payload_.push_back(b);
        ck_a_ += b;
        ck_b_ += ck_a_;
        if (payload_.size() == expected_) state_ = State::kCkA;
        break;
      case State::kCkA:
        rx_ck_a_ = b;
        state_ = State::kCkB;
        break;
      case State::kCkB:
        if (rx_ck_a_ == ck_a_ && b == ck_b_) {
          frames_ok_++;
          frame_done();
        } else {
          checksum_errors_++;
        }
        state_ = State::kSync1;
        break;
    }
  }
}

void Parser::frame_done() {
  if (header_[0] == kClassNav && header_[1] == kIdPvt && payload_.size() == kPvtLen && on_pvt) {
    on_pvt(decode_nav_pvt(payload_.data()));
  }
}

std::vector<uint8_t> frame(uint8_t cls, uint8_t id, const std::vector<uint8_t>& payload) {
  std::vector<uint8_t> f{0xB5, 0x62, cls, id, static_cast<uint8_t>(payload.size() & 0xFF),
                         static_cast<uint8_t>(payload.size() >> 8)};
  f.insert(f.end(), payload.begin(), payload.end());
  uint8_t a = 0, b = 0;
  for (size_t i = 2; i < f.size(); i++) {
    a += f[i];
    b += a;
  }
  f.push_back(a);
  f.push_back(b);
  return f;
}

}  // namespace ubx
