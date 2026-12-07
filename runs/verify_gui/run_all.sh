cd "$(dirname "$0")/../.."
for f in models/press_ex14a_gui.cfg runs/verify_gui/base_as_14a.cfg models/press_ex14b_gui.cfg models/press_ex14c_gui.cfg; do
  powershell -NoProfile -ExecutionPolicy Bypass -File run_jaamsim.ps1 "$f"
done
.venv/Scripts/python.exe runs/verify_gui/compare.py \
  models/press_ex14a_gui.dat=runs/press_ex14a.dat \
  runs/verify_gui/base_as_14a.dat=runs/press_ex14a.dat \
  models/press_ex14b_gui.dat=runs/press_ex14b.dat \
  models/press_ex14c_gui.dat=runs/press_ex14c.dat
echo VERIFY_DONE
