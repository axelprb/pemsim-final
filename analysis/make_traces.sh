#!/usr/bin/env bash
# Membuat model trace (No. 10b) dari model utama + override, lalu menjalankannya di JaamSim.
# Skenario 13 = Kasus C, low-frequency, resume; 16 = Kasus C, high-frequency, resume.
cd "$(dirname "$0")/.."
for sc in 13 16; do
  out=runs/trace/trace_sc${sc}.cfg
  { cat models/downtime_ex10-13.cfg; cat <<CFG

# ---- override untuk trace antrean vs waktu (1 replikasi)
Define ExpressionLogger { QTrace }
QTrace  DataSource { { '[MachineQ].QueueLength' } { '[Machine].down' } { '[Machine].nFail' } }
QTrace  ValueTraceList { { '[MachineQ].QueueLength' } { '[Machine].down' } }
Simulation  StartingScenarioNumber { $sc }
Simulation  EndingScenarioNumber { $sc }
Simulation  NumberOfReplications { 1 }
CFG
  } > "$out"
  powershell -NoProfile -ExecutionPolicy Bypass -File run_jaamsim.ps1 "$out"
done
