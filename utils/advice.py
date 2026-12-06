"""Disease knowledge base lookup and the bilingual (Tamil / English) voice and alert messages."""

import json
import os
import re

KB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "disease_info.json")

LEVEL_LABEL = {
    "en": {"healthy": "Healthy", "mild": "Mild", "moderate": "Moderate", "severe": "Severe"},
    "ta": {"healthy": "ஆரோக்கியம்", "mild": "லேசானது", "moderate": "மிதமானது", "severe": "கடுமையானது"},
}
LEVEL_ADJ_TA = {"mild": "லேசான", "moderate": "மிதமான", "severe": "கடுமையான"}

HEALTHY_TEXT = {
    "symptoms": {
        "en": "Leaf looks green and healthy. No disease spots were found.",
        "ta": "இலை பச்சையாகவும் ஆரோக்கியமாகவும் உள்ளது. நோய்ப் புள்ளிகள் எதுவும் இல்லை.",
    },
    "organic": {
        "en": "Keep applying compost or vermicompost and spray neem oil 3% once a month as protection.",
        "ta": "தொழு உரம் அல்லது மண்புழு உரம் இடவும்; பாதுகாப்பிற்காக மாதம் ஒருமுறை 3% வேப்ப எண்ணெய் தெளிக்கவும்.",
    },
    "chemical": {"en": "No chemical spray is needed.", "ta": "இரசாயன மருந்து தேவையில்லை."},
    "prevention": {
        "en": "Check the plants every week, water at the base, and use balanced fertilizer.",
        "ta": "வாரந்தோறும் செடிகளைக் கண்காணிக்கவும், வேரில் நீர் பாய்ச்சவும், சமச்சீர் உரம் இடவும்.",
    },
}

REJECT_MESSAGES = {
    "dark": {
        "en": "The photo is too dark. Please take it again in daylight.",
        "ta": "படம் மிகவும் இருட்டாக உள்ளது. பகல் வெளிச்சத்தில் மீண்டும் படம் எடுக்கவும்.",
    },
    "bright": {
        "en": "The photo is too bright. Please avoid direct sunlight or flash and try again.",
        "ta": "படம் அதிக வெளிச்சமாக உள்ளது. நேரடி சூரிய ஒளி அல்லது ஃபிளாஷ் இல்லாமல் மீண்டும் எடுக்கவும்.",
    },
    "blurry": {
        "en": "The photo is not clear. Hold the camera steady and take it again.",
        "ta": "படம் தெளிவாக இல்லை. கேமராவை அசையாமல் பிடித்து மீண்டும் படம் எடுக்கவும்.",
    },
    "not_leaf": {
        "en": "This does not look like a plant leaf. Please upload a photo of a single leaf.",
        "ta": "இது தாவர இலை போல் தெரியவில்லை. தயவுசெய்து ஒரு இலையின் படத்தைப் பதிவேற்றவும்.",
    },
    "uncertain": {
        "en": "I am not sure about this image. Please take a closer photo of one leaf in good light.",
        "ta": "இந்தப் படத்தை உறுதியாகக் கண்டறிய முடியவில்லை. ஒரு இலையை நெருக்கமாக, நல்ல வெளிச்சத்தில் மீண்டும் படம் எடுக்கவும்.",
    },
}


def normalize(name):
    """'Corn_(maize)___Common_rust_' -> 'corncommonrust' (works for Kaggle and TFDS folder names)."""
    name = re.sub(r"\(.*?\)", "", name)
    return re.sub(r"[^a-z0-9]", "", name.lower())


with open(KB_PATH, encoding="utf-8") as _f:
    _KB = json.load(_f)
CROPS = {normalize(k): v for k, v in _KB["crops"].items()}
DISEASES = {normalize(k): v for k, v in _KB["diseases"].items()}


def _pretty(text):
    return re.sub(r"\s+", " ", re.sub(r"\(.*?\)", "", text).replace("_", " ")).strip(" ,").title()


def get_info(class_name):
    """Everything the UI needs about one predicted class, in both languages."""
    crop_part, _, disease_part = class_name.partition("___")
    crop = CROPS.get(normalize(crop_part), {"en": _pretty(crop_part), "ta": _pretty(crop_part)})
    healthy = "healthy" in class_name.lower()

    if healthy:
        return {
            "class_name": class_name,
            "healthy": True,
            "crop": crop,
            "disease": {"en": "Healthy", "ta": "ஆரோக்கியமானது"},
            "pathogen": "-",
            **HEALTHY_TEXT,
        }

    entry = DISEASES.get(normalize(class_name))
    if entry is None:  # unknown class -> generic advice so the app never crashes
        name = _pretty(disease_part or class_name)
        entry = {
            "name": {"en": name, "ta": name},
            "pathogen": "Unknown",
            "symptoms": {"en": "See the highlighted spots on the leaf.", "ta": "இலையில் குறிக்கப்பட்ட புள்ளிகளைப் பார்க்கவும்."},
            "organic": {"en": "Remove infected leaves and spray neem oil 3%.", "ta": "பாதிக்கப்பட்ட இலைகளை அகற்றி 3% வேப்ப எண்ணெய் தெளிக்கவும்."},
            "chemical": {"en": "Consult your local agriculture officer.", "ta": "உங்கள் உள்ளூர் வேளாண் அலுவலரை அணுகவும்."},
            "prevention": {"en": "Rotate crops and keep the field clean.", "ta": "பயிர் சுழற்சி செய்யவும், வயலைச் சுத்தமாக வைக்கவும்."},
        }
    return {
        "class_name": class_name,
        "healthy": False,
        "crop": crop,
        "disease": entry["name"],
        "pathogen": entry.get("pathogen", ""),
        "symptoms": entry["symptoms"],
        "organic": entry["organic"],
        "chemical": entry["chemical"],
        "prevention": entry["prevention"],
    }


def _speakable(text, lang):
    """Expands short forms so the TTS engine reads them properly."""
    if lang == "ta":
        reps = [("மி.லி", " மில்லி லிட்டர் "), ("செ.மீ", " சென்டிமீட்டர் "), ("எ.கா.", "உதாரணமாக"), ("%", " சதவீதம் "), ("–", " முதல் "), ("+", " மற்றும் ")]
    else:
        reps = [("ml/L", " millilitres per litre"), ("g/L", " grams per litre"), ("%", " percent"), ("–", " to "), ("+", " and ")]
    for a, b in reps:
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


def voice_message(info, confidence, severity, level, lang):
    conf = round(confidence * 100)
    sev = round(severity)
    if lang == "ta":
        if info["healthy"]:
            text = f"நல்ல செய்தி! உங்கள் {info['crop']['ta']} செடி ஆரோக்கியமாக உள்ளது. நம்பகத்தன்மை {conf} சதவீதம். தொடர்ந்து கண்காணிக்கவும்."
        else:
            urgent = "எச்சரிக்கை! 24 மணி நேரத்திற்குள் சிகிச்சை அளிக்கவும். " if level == "severe" else ""
            text = (
                f"உங்கள் {info['crop']['ta']} செடியில் {info['disease']['ta']} கண்டறியப்பட்டுள்ளது. "
                f"நம்பகத்தன்மை {conf} சதவீதம். பாதிப்பு {sev} சதவீதம், இது {LEVEL_ADJ_TA[level]} நிலை. "
                f"{urgent}இயற்கை தீர்வு: {info['organic']['ta']}"
            )
    else:
        if info["healthy"]:
            text = f"Good news! Your {info['crop']['en']} plant is healthy, with {conf} percent confidence. Keep monitoring it."
        else:
            urgent = "Warning! Treat the crop within 24 hours. " if level == "severe" else ""
            text = (
                f"{info['disease']['en']} detected on your {info['crop']['en']} plant with {conf} percent confidence. "
                f"About {sev} percent of the leaf is affected, which is {LEVEL_LABEL['en'][level].lower()}. "
                f"{urgent}Organic remedy: {info['organic']['en']}"
            )
    return _speakable(text, lang)


def reject_message(reason, lang):
    lang = "ta" if lang == "ta" else "en"
    return REJECT_MESSAGES.get(reason, REJECT_MESSAGES["uncertain"])[lang]
