#!/bin/sh
# Firmware vom Raspberry Pi in den STM32 der Hauptplatine schreiben (SWD).
#
#   ./flash.sh [minimo-firmware.elf]        normal, Mäher läuft
#   ./flash.sh --srst [minimo-firmware.elf] leerer/blockierter Chip:
#                                           Power-Taster dabei gedrückt halten
#
# Braucht openocd (sudo apt install openocd). GPIOCHIP=<n> wählt einen
# anderen gpiochip (Pi 4: 0).
set -eu

dir=$(cd "$(dirname "$0")" && pwd)
srst=0
if [ "${1:-}" = "--srst" ]; then
  srst=1
  shift
fi
elf=${1:-minimo-firmware.elf}
chip=${GPIOCHIP:-0}

if [ ! -f "$elf" ]; then
  echo "Datei nicht gefunden: $elf" >&2
  exit 1
fi

# OpenMower (mower_comms) während des Flashens anhalten wäre nett, ist aber
# nicht nötig: der Notaus-Dienst ist während des Schreibens einfach weg.
status=0
openocd -c "set GPIOCHIP $chip" -c "set MINIMO_SRST $srst" -f "$dir/minimo-swd.cfg" \
  -c "init" -c "halt" -c "minimo_motors_off" \
  -c "program {$elf} verify reset exit" || status=$?

# SWD- und Reset-Leitungen wieder als Eingang ohne Pull (wie config.txt),
# damit der Pi NRST nicht festhält.
if command -v pinctrl >/dev/null 2>&1; then
  pinctrl set 23-25 ip pn
fi

if [ "$status" -ne 0 ]; then
  echo "Flashen fehlgeschlagen (openocd $status)" >&2
  exit "$status"
fi
echo "Firmware geschrieben und gestartet."
