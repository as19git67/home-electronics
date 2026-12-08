// Datenquelle des GPS-Dienstes: die serielle Schnittstelle zum ZED-F9P oder,
// für Tests ohne Hardware, eine aufgezeichnete UBX-Datei.
#pragma once

#include <sys/types.h>

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <mutex>
#include <string>

class Port {
 public:
  virtual ~Port() = default;
  // Öffnet die Quelle (erneut) mit der Baudrate. false bei Fehler.
  virtual bool open(uint32_t baudrate) = 0;
  // Liest höchstens len Byte; wartet dabei höchstens etwa 100 ms. <0 bei Fehler.
  virtual ssize_t read(uint8_t* buf, size_t len) = 0;
  // Schreibt RTCM-Korrekturdaten zum Empfänger.
  virtual bool write(const uint8_t* buf, size_t len) = 0;
  virtual uint32_t baudrate() const = 0;
};

class SerialPort : public Port {
 public:
  explicit SerialPort(std::string device) : device_(std::move(device)) {}
  ~SerialPort() override;
  bool open(uint32_t baudrate) override;
  ssize_t read(uint8_t* buf, size_t len) override;
  bool write(const uint8_t* buf, size_t len) override;
  uint32_t baudrate() const override { return baudrate_; }

 private:
  std::string device_;
  std::atomic<int> fd_{-1};
  std::mutex write_mutex_;
  uint32_t baudrate_ = 0;
};

// Spielt eine UBX-Aufzeichnung in Endlosschleife ab (je Lesevorgang ein Stück,
// dazwischen eine Pause) und meldet geschriebene RTCM-Bytes auf stdout.
class ReplayPort : public Port {
 public:
  explicit ReplayPort(std::string file) : file_(std::move(file)) {}
  ~ReplayPort() override;
  bool open(uint32_t baudrate) override;
  ssize_t read(uint8_t* buf, size_t len) override;
  bool write(const uint8_t* buf, size_t len) override;
  uint32_t baudrate() const override { return baudrate_; }

 private:
  std::string file_;
  FILE* f_ = nullptr;
  uint32_t baudrate_ = 0;
  std::atomic<uint64_t> rtcm_bytes_{0};
};

std::unique_ptr<Port> make_port(const std::string& spec);
