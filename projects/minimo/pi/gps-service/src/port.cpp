#include "port.hpp"

#include <fcntl.h>
#include <poll.h>
#include <termios.h>
#include <unistd.h>

#include <chrono>
#include <thread>

namespace {

speed_t to_speed(uint32_t baud) {
  switch (baud) {
    case 9600: return B9600;
    case 19200: return B19200;
    case 38400: return B38400;
    case 57600: return B57600;
    case 115200: return B115200;
    case 230400: return B230400;
    case 460800: return B460800;
    case 921600: return B921600;
    default: return 0;
  }
}

}  // namespace

SerialPort::~SerialPort() {
  if (fd_ >= 0) ::close(fd_);
}

bool SerialPort::open(uint32_t baudrate) {
  const speed_t speed = to_speed(baudrate);
  if (speed == 0) {
    std::fprintf(stderr, "Baudrate %u nicht unterstützt\n", baudrate);
    return false;
  }
  std::lock_guard lk(write_mutex_);
  if (fd_ >= 0) {
    ::close(fd_);
    fd_ = -1;
  }
  const int fd = ::open(device_.c_str(), O_RDWR | O_NOCTTY | O_CLOEXEC);
  if (fd < 0) {
    std::perror(device_.c_str());
    return false;
  }
  termios tio{};
  tcgetattr(fd, &tio);
  cfmakeraw(&tio);
  tio.c_cflag |= CLOCAL | CREAD;
  tio.c_cflag &= ~CRTSCTS;
  tio.c_cc[VMIN] = 0;
  tio.c_cc[VTIME] = 0;
  cfsetispeed(&tio, speed);
  cfsetospeed(&tio, speed);
  if (tcsetattr(fd, TCSANOW, &tio) != 0) {
    std::perror("tcsetattr");
    ::close(fd);
    return false;
  }
  tcflush(fd, TCIOFLUSH);
  fd_ = fd;
  baudrate_ = baudrate;
  return true;
}

ssize_t SerialPort::read(uint8_t* buf, size_t len) {
  const int fd = fd_;
  if (fd < 0) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
    return 0;
  }
  pollfd p{fd, POLLIN, 0};
  const int r = ::poll(&p, 1, 100);
  if (r <= 0) return r;
  return ::read(fd, buf, len);
}

bool SerialPort::write(const uint8_t* buf, size_t len) {
  std::lock_guard lk(write_mutex_);
  size_t done = 0;
  while (fd_ >= 0 && done < len) {
    const ssize_t n = ::write(fd_, buf + done, len - done);
    if (n <= 0) return false;
    done += static_cast<size_t>(n);
  }
  return done == len;
}

ReplayPort::~ReplayPort() {
  if (f_) std::fclose(f_);
}

bool ReplayPort::open(uint32_t baudrate) {
  if (f_) std::fclose(f_);
  f_ = std::fopen(file_.c_str(), "rb");
  if (!f_) {
    std::perror(file_.c_str());
    return false;
  }
  baudrate_ = baudrate;
  return true;
}

ssize_t ReplayPort::read(uint8_t* buf, size_t len) {
  std::this_thread::sleep_for(std::chrono::milliseconds(20));
  if (!f_) return 0;
  // Kleine Stücke, damit die Rahmen wie von der Schnittstelle zerteilt ankommen
  size_t n = std::fread(buf, 1, len < 37 ? len : 37, f_);
  if (n == 0) {
    std::rewind(f_);
    n = std::fread(buf, 1, len < 37 ? len : 37, f_);
  }
  return static_cast<ssize_t>(n);
}

bool ReplayPort::write(const uint8_t*, size_t len) {
  rtcm_bytes_ += len;
  std::printf("rtcm %llu\n", static_cast<unsigned long long>(rtcm_bytes_.load()));
  std::fflush(stdout);
  return true;
}

std::unique_ptr<Port> make_port(const std::string& spec) {
  const std::string prefix = "replay:";
  if (spec.rfind(prefix, 0) == 0) return std::make_unique<ReplayPort>(spec.substr(prefix.size()));
  return std::make_unique<SerialPort>(spec);
}
