# 🌿 Uzhavan AI (உழவன் AI): AI-Powered Crop Disease Detection

A local web app that finds plant diseases from a leaf photo, shows **where** the disease is, estimates **how severe** it is, recommends **organic and chemical treatments**, and gives a **Tamil voice alert**, so farmers with low literacy can use it too.

![Python](https://img.shields.io/badge/Python-3.11-blue) ![TensorFlow](https://img.shields.io/badge/TensorFlow-Keras-orange) ![OpenCV](https://img.shields.io/badge/OpenCV-4-green) ![Flask](https://img.shields.io/badge/Flask-3-black)

## ✨ Features
- **Disease detection**: MobileNetV2 transfer learning on PlantVillage (38 classes, 14 crops), top-3 predictions with confidence
- **Explainable AI**: a Grad-CAM heatmap shows which part of the leaf the model used
- **Severity estimation**: OpenCV HSV segmentation calculates the % of the leaf that is infected → Mild / Moderate / Severe
- **Tamil voice alerts**: gTTS; an urgent warning for severe cases; browser speech as the offline fallback
- **Smart quality check**: rejects dark, over-exposed, blurry and non-leaf images
- **Treatment advice**: symptoms, organic remedy, chemical remedy, prevention (Tamil + English)
- **Live camera scan** from the browser
- **Farm dashboard**: scan history, charts, printable PDF report
- **Bilingual UI**: one-click Tamil ⇄ English

## 🏗️ Architecture
```
Leaf image ─► OpenCV quality check ─► MobileNetV2 CNN ─► Top-3 classes
                                          │
                     Grad-CAM heatmap ◄───┤
              HSV severity estimation ◄───┤
           Knowledge base (Tamil/Eng) ◄───┤
                 gTTS Tamil voice alert ◄─┤
                    SQLite history ◄──────┘ ─► Dashboard + PDF report
```

## 🧰 Tech Stack
Python · TensorFlow/Keras · OpenCV · Flask · HTML/CSS/JavaScript · Bootstrap 5 · Chart.js · gTTS · SQLite · Git/GitHub

## 📊 Results
| Metric | Value |
|---|---|
| Dataset | PlantVillage, 54,305 images, 38 classes (80% train / 20% validation) |
| Model | MobileNetV2 (ImageNet) + GAP + Dropout + Dense(38), fine-tuned |
| Validation accuracy | **XX.X %** |

![Training curves](screenshots/training_curves.png)

## 🚀 Run Locally
```bash
git clone https://github.com/YOUR-USERNAME/uzhavan-ai-crop-disease-detection.git
cd uzhavan-ai-crop-disease-detection
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python check_setup.py
python app.py
```
Open http://127.0.0.1:5000

To retrain the model, run `training/train_model.py` on Google Colab (GPU) and copy `crop_model.keras` + `class_names.json` into `model/`. See [STEPS.md](STEPS.md) for the full guide.

## 📁 Project Structure
```
├── app.py                  # Flask routes and prediction pipeline
├── check_setup.py          # environment checker
├── training/train_model.py # Colab training script
├── model/                  # crop_model.keras + class_names.json
├── utils/
│   ├── image_utils.py      # OpenCV: quality, segmentation, severity, heatmap
│   ├── model_utils.py      # model loading, prediction, Grad-CAM
│   ├── advice.py           # knowledge base + Tamil/English messages
│   ├── tts.py              # gTTS voice with caching
│   └── db.py               # SQLite history
├── data/disease_info.json  # remedies in Tamil + English
├── templates/              # index, history, report pages
└── static/                 # css, js, uploads, audio
```

## 📸 Screenshots
_Add your screenshots from the `screenshots/` folder here._

## ⚠️ Limitations and Future Work
- PlantVillage images have plain backgrounds; accuracy on field photos is lower → train on PlantDoc / field images
- Add Tamil Nadu crops: paddy, banana, sugarcane, groundnut
- TFLite mobile app, weather-based disease risk, SMS/WhatsApp alerts

## 📜 Disclaimer
The AI advice is a guide only. Consult a local agriculture officer before applying chemicals and follow the product label.
