"""Run `python check_setup.py` to verify your laptop is ready before starting the app."""

import importlib
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
ok = True


def check(label, passed, hint=""):
    global ok
    print(f"  [{'OK' if passed else 'XX'}] {label}" + ("" if passed else f"  ->  {hint}"))
    ok = ok and passed


print(f"Python {sys.version.split()[0]}")
check("Python version 3.10 - 3.12", (3, 10) <= sys.version_info[:2] <= (3, 12),
      "TensorFlow may not support this Python. Install Python 3.11 and create the venv with it.")

for mod, pip_name in [("flask", "flask"), ("cv2", "opencv-python"), ("numpy", "numpy"), ("gtts", "gTTS"), ("tensorflow", "tensorflow")]:
    try:
        m = importlib.import_module(mod)
        check(f"{pip_name} {getattr(m, '__version__', '')}", True)
    except Exception as exc:  # noqa: BLE001
        check(pip_name, False, f"pip install {pip_name}   ({exc})")

model_path = os.path.join(BASE, "model", "crop_model.keras")
classes_path = os.path.join(BASE, "model", "class_names.json")
check("model/crop_model.keras exists", os.path.exists(model_path), "Train on Colab and copy the file into model/")
check("model/class_names.json exists", os.path.exists(classes_path), "Copy it from output.zip into model/")

if os.path.exists(classes_path):
    sys.path.insert(0, BASE)
    from utils import advice

    names = json.load(open(classes_path, encoding="utf-8"))
    missing = [n for n in names if "healthy" not in n.lower() and advice.normalize(n) not in advice.DISEASES]
    check(f"{len(names)} classes, all have Tamil/English advice", not missing, f"No advice for: {missing}")

print("\nAll good! Run:  python app.py" if ok else "\nFix the XX items above, then run this again.")
