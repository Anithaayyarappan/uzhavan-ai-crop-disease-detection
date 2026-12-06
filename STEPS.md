# Uzhavan AI: Build the Whole Project in 1 Day

All the code is already written in this folder. Your job today is to **set it up, train the model, test it, push it to GitHub and prepare your demo**. Follow the steps in order and tick each box.

| Time | Phase | What you get |
|---|---|---|
| 0:00 – 0:30 | Step 1: Install tools | Python, Git, VS Code ready |
| 0:30 – 1:00 | Step 2: Set up the project | venv + libraries installed |
| 1:00 – 2:30 | Step 3: Train the model on Colab | `crop_model.keras`, graphs |
| (during training) | Step 4: Understand the code | You can explain every file |
| 2:30 – 3:15 | Step 5: Connect the model and run the app | Working website |
| 3:15 – 4:15 | Step 6: Test every feature | Test checklist done |
| 4:15 – 5:00 | Step 7: Git and GitHub | Public repo with README |
| 5:00 – 7:00 | Step 8: Report, PPT, screenshots | Submission material |
| 7:00 – 8:00 | Step 9: Demo rehearsal and viva prep | Ready to present |

---

## STEP 1: Install the tools (30 min)

- [ ] **Python 3.11** (TensorFlow does NOT support the newest Python versions yet)
  - Download from https://www.python.org/downloads/release/python-3119/ → "Windows installer (64-bit)"
  - ✅ Tick **"Add python.exe to PATH"** during installation
  - Check: open PowerShell and run `py -3.11 --version`
- [ ] **Git**: https://git-scm.com/download/win (keep the default options). Check: `git --version`
- [ ] **VS Code**: https://code.visualstudio.com/ + the "Python" extension
- [ ] **GitHub account**: https://github.com/signup
- [ ] **Google account** (for Google Colab, which gives a free GPU)
- [ ] A **webcam** or phone (for the live camera demo)

---

## STEP 2: Set up the project (30 min)

1. Put the `crop-disease-detection` folder somewhere simple, e.g. `D:\projects\crop-disease-detection`.
2. Open the folder in VS Code → **Terminal → New Terminal** (PowerShell).
3. Create and activate a virtual environment:

```powershell
py -3.11 -m venv venv
```
```powershell
.\venv\Scripts\Activate.ps1
```

> If you see "running scripts is disabled", run this once and then activate again:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

4. You should now see `(venv)` at the start of the prompt. Install the libraries (TensorFlow is ~500 MB, so this takes 5–10 min; **start Step 3 while it installs**):

```powershell
pip install --upgrade pip
```
```powershell
pip install -r requirements.txt
```

5. In VS Code press `Ctrl+Shift+P` → "Python: Select Interpreter" → choose the one inside `venv`.

---

## STEP 3: Train the model on Google Colab (≈ 1 – 1.5 hours, mostly waiting)

Training on a laptop CPU would take many hours. Colab's free GPU does it in about 30–60 minutes.

1. Go to https://colab.research.google.com → **New notebook**.
2. **Runtime → Change runtime type → T4 GPU → Save**. (Very important!)
3. Click the 📁 **Files** icon on the left → **Upload** → choose `training/train_model.py`.
4. In the first cell, paste and run (▶):

```python
!pip -q install kagglehub
!python train_model.py
```

5. What happens:
   - Downloads the PlantVillage dataset (54,000+ leaf images, 38 classes) — 2–5 min
   - Phase 1: trains the new classifier head (5 epochs) — about 4–6 min per epoch
   - Phase 2: fine-tunes the top of MobileNetV2 (3 epochs)
   - Expected validation accuracy: **95–98%**
6. When you see `DONE! Download this file: /content/output.zip`, right-click `output.zip` in the Files panel → **Download**.

> **Short on time?** Use `!python train_model.py --epochs 3 --fine_tune_epochs 1` (≈ 20 min, still ~93–96%).
> **Colab disconnected?** Keep the tab open and active. If it resets, just run the cell again.
> **Dataset download error?** Download "PlantVillage dataset" from Kaggle manually, upload or unzip it in Colab, and run `!python train_model.py --data_dir /content/plantvillage`.

7. Unzip `output.zip`. You will get:

| File | Use it for |
|---|---|
| `crop_model.keras` | copy into `model/` |
| `class_names.json` | copy into `model/` |
| `versions.txt` | the TensorFlow version to install on your laptop |
| `training_curves.png`, `confusion_matrix.png`, `classification_report.txt` | report + PPT |
| `sample_images/` | copy into `sample_images/`, used for testing and the demo |

---

## STEP 4: Understand the code (while the model trains)

Read the files in this order. You MUST be able to explain them in the viva.

| File | What it does |
|---|---|
| `training/train_model.py` | Loads the dataset, applies augmentation, builds MobileNetV2 + a custom head, trains in 2 phases, saves the model + graphs |
| `app.py` | Flask server. `/predict` runs the whole pipeline (quality check → CNN → Grad-CAM → severity → voice → database) |
| `utils/image_utils.py` | **OpenCV**: blur check (Laplacian variance), brightness check, leaf check (HSV colour ratio), leaf segmentation, severity %, heatmap overlay |
| `utils/model_utils.py` | Loads the Keras model, top-3 prediction, **Grad-CAM** (gradients of the class score w.r.t. the last conv layer) |
| `utils/advice.py` | Looks up the disease in `data/disease_info.json` and builds the Tamil/English voice message |
| `utils/tts.py` | **gTTS Tamil voice**, cached as mp3 files |
| `utils/db.py` | SQLite scan history |
| `data/disease_info.json` | Knowledge base: Tamil + English names, symptoms, organic/chemical remedies, prevention for all 26 diseases |
| `templates/*.html` | Bootstrap pages: scan, dashboard, printable report |
| `static/js/app.js` | Upload, drag-drop, webcam capture, calls `/predict`, shows results, plays the voice |
| `static/js/history.js` | Dashboard charts (Chart.js) |
| `static/js/i18n.js` | Tamil ⇄ English switch for the interface |

**The full pipeline for one image:**
```
Image → OpenCV quality check (dark? bright? blurry? not a leaf?) ──fail──> Tamil voice: "please retake"
      → resize 224×224 → MobileNetV2 CNN → softmax over 38 classes → top-3
      → confidence < 50%? ──yes──> "not sure, retake"
      → Grad-CAM heatmap (where the AI looked)
      → HSV segmentation → % of leaf that is not green = severity → Mild / Moderate / Severe
      → disease_info.json → remedies (Tamil + English)
      → gTTS → Tamil voice alert (urgent warning if Severe)
      → save to SQLite → dashboard + printable PDF report
```

---

## STEP 5: Connect the model and run the app (45 min)

1. Copy `crop_model.keras` and `class_names.json` into the `model/` folder.
2. Copy the images from `sample_images/` in the zip into the project's `sample_images/` folder.
3. **Match the TensorFlow version.** Open `versions.txt` and install exactly that version, e.g.:

```powershell
pip install tensorflow==2.19.0
```
(use the number from YOUR versions.txt)

4. Check that everything is ready:

```powershell
python check_setup.py
```
Every line should show `[OK]`.

5. Start the app:

```powershell
python app.py
```

6. Open **http://127.0.0.1:5000** in Chrome. The first start takes 10–20 seconds while TensorFlow loads.

> Keep the terminal open while using the app. Press `Ctrl+C` to stop it.
> **Internet is needed** for the Tamil voice (gTTS) and the Bootstrap/Chart.js styles. If gTTS fails, the app falls back to the browser's own voice automatically.

---

## STEP 6: Test every feature (1 hour)

Write down the results; they go in your report's "Testing" chapter.

| # | Test | Expected result | ✓ |
|---|---|---|---|
| 1 | Upload a diseased tomato leaf from `sample_images/` | Correct disease, confidence > 80%, 3 images shown | ☐ |
| 2 | Upload a healthy leaf | "Healthy", green badge, "good news" voice | ☐ |
| 3 | Listen to the voice | Tamil speech plays automatically | ☐ |
| 4 | Click **English** in the navbar | Whole page switches to English | ☐ |
| 5 | Click "Play Voice Alert" after switching language | Voice plays in the new language | ☐ |
| 6 | Upload a selfie / a photo of a chair | "This does not look like a plant leaf" | ☐ |
| 7 | Upload a very dark photo | "Photo is too dark" | ☐ |
| 8 | Upload a blurry photo (move the phone while shooting) | "Photo is not clear" | ☐ |
| 9 | Live Camera → Start → hold a leaf (or a phone showing a leaf) → Capture → Analyze | Works like upload | ☐ |
| 10 | Find a "Severe" case (e.g. late blight) | Red badge, urgent alert box, "24 hours" voice warning | ☐ |
| 11 | Open **History** | Table, 4 counters, 3 charts | ☐ |
| 12 | Click **Report / PDF** → Print → "Save as PDF" | Clean A4 report in Tamil | ☐ |
| 13 | Test 3 real leaf photos from a garden (Google images also work) | Note the results honestly | ☐ |

**Tuning (only if needed):** thresholds are at the top of `utils/image_utils.py` (`BLUR_THRESHOLD`, `PLANT_RATIO_MIN`, …) and `CONFIDENCE_THRESHOLD` in `app.py`.

> **Honest note for the viva:** PlantVillage photos are taken on plain backgrounds, so accuracy on real field photos is lower than the 95%+ test accuracy. Say this. It shows maturity. Future work: train on field images (e.g. the PlantDoc dataset).

---

## STEP 7: Git and GitHub (45 min)

1. Set your name (once per computer):

```powershell
git config --global user.name "Your Name"
```
```powershell
git config --global user.email "you@example.com"
```

2. Create the local repository and the first commit:

```powershell
git init
```
```powershell
git add .
```
```powershell
git commit -m "Initial commit: Uzhavan AI crop disease detection"
```

3. On GitHub: **+ → New repository** → name `uzhavan-ai-crop-disease-detection` → Public → **do NOT** tick "Add README" → Create.
4. Connect and push (copy the URL GitHub shows you):

```powershell
git branch -M main
```
```powershell
git remote add origin https://github.com/YOUR-USERNAME/uzhavan-ai-crop-disease-detection.git
```
```powershell
git push -u origin main
```
A browser window asks you to sign in to GitHub the first time.

5. Make a few meaningful commits while you finish (examiners look at the commit history):

```powershell
git add .
```
```powershell
git commit -m "Add screenshots and training results"
```
```powershell
git push
```

6. On the GitHub page: add a description and the topics `deep-learning`, `tensorflow`, `flask`, `opencv`, `agriculture`, `tamil`.

> `.gitignore` already excludes `venv/`, the database and uploaded images. The model file (~10–15 MB) is fine to push.

---

## STEP 8: Report, PPT and screenshots (2 hours)

1. Take screenshots (`Win + Shift + S`) and save them in `screenshots/`:
   - home page (Tamil), result page with all 3 images, severe alert, "not a leaf" rejection, dashboard, PDF report, English mode
2. Add `training_curves.png` and `confusion_matrix.png` to `screenshots/`.
3. Fill in the accuracy in `README.md` (search for `XX`).
4. **Report chapters:** Abstract · Introduction (problem: crop loss, Tamil farmers, low literacy) · Literature survey (3–5 papers on CNN plant disease detection) · Dataset (PlantVillage, 38 classes, 54,305 images, 80/20 split) · Proposed system + architecture diagram (use the pipeline in Step 4) · Modules (Quality check, CNN, Grad-CAM, Severity, Voice, Dashboard) · Implementation · Results (accuracy, graphs, confusion matrix, screenshots) · Testing (table from Step 6) · Conclusion and future work.
5. **PPT (12–15 slides):** Title → Problem → Objectives → Existing vs proposed → Architecture → Dataset → Model (MobileNetV2 + transfer learning) → Innovations (Grad-CAM, severity, Tamil voice, quality check) → Results → Screenshots → Demo → Future scope → Thank you.
6. Record a 2-minute screen video of the demo (`Win + Alt + R` with Xbox Game Bar) as a backup in case the live demo fails.

---

## STEP 9: Demo rehearsal and viva prep (1 hour)

**Demo script (3 minutes):**
1. "Farmers lose 20–40% of crops to disease; many can't read English apps." → open the app in Tamil.
2. Upload a diseased leaf → point at the **Grad-CAM** ("the AI looked here") and **severity %** → the Tamil voice plays.
3. Upload a selfie → show the rejection ("our system doesn't give wrong answers for non-leaf images").
4. Live camera scan.
5. Dashboard + print the PDF report.

**Likely viva questions (prepare answers):**
1. *Why MobileNetV2?* Small (3.4M parameters), fast on a CPU, good accuracy, made for mobile/edge devices.
2. *What is transfer learning?* Reusing ImageNet-trained features, training only a new head first, then fine-tuning the top layers with a small learning rate.
3. *Why data augmentation?* Flips/rotation/zoom/contrast create variety → less overfitting.
4. *What is Grad-CAM?* It takes the gradients of the predicted class score with respect to the last convolutional feature map, weights each channel by its average gradient, and shows the result as a heatmap.
5. *How is severity calculated?* Segment the leaf (HSV saturation mask + largest contour), count pixels that are not green (hue outside 35–90), divide by the leaf area.
6. *How do you detect blur?* Variance of the Laplacian. Sharp images have strong edges → high variance.
7. *Why softmax and sparse categorical cross-entropy?* Multi-class, single label, integer labels.
8. *Accuracy vs precision vs recall vs F1?* Show `classification_report.txt`.
9. *Why Flask?* Lightweight Python web framework, easy to serve a Keras model locally.
10. *How does Tamil TTS work?* gTTS sends the text to Google's TTS and saves an mp3; it's cached so repeats are instant; the browser speech engine is the offline fallback.
11. *Limitations?* Lab-style dataset, 14 crops only, needs internet for voice, the heuristic severity is affected by lighting.
12. *Future scope?* Field-image dataset (PlantDoc), more Tamil Nadu crops (paddy, banana, sugarcane), mobile app / TFLite, weather-based risk alerts, WhatsApp/SMS alerts.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip install tensorflow` → "No matching distribution" | Your Python is too new. Install Python 3.11 and recreate the venv with `py -3.11 -m venv venv` |
| `Could not load the model ...` | TensorFlow version on the laptop ≠ Colab. Install the version in `versions.txt` |
| `Model files not found` banner | `crop_model.keras` and `class_names.json` are not in `model/` |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| No voice | Check the internet connection; unmute the browser tab; click "Play Voice Alert" |
| Camera doesn't start | Use Chrome on `http://127.0.0.1:5000` (not the IP address); allow camera permission |
| Real photos rejected as "not a leaf" | Lower `PLANT_RATIO_MIN` in `utils/image_utils.py` |
| Port 5000 busy | Change the last line of `app.py` to `app.run(debug=True, use_reloader=False, port=5001)` |
| `git push` asks for a password | Sign in through the browser window that opens (Git Credential Manager) |
