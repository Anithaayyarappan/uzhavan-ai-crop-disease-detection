// Simple Tamil / English switch. Any element with data-i18n="key" gets its text from this table.
const I18N = {
  en: {
    nav_scan: "Scan", nav_history: "History",
    footer: "AI advice is a guide only. Consult your local agriculture officer before spraying chemicals.",
    hero_title: "AI Crop Doctor",
    hero_sub: "Take a photo of a leaf. Get the disease, its severity and the treatment, spoken in Tamil.",
    tab_upload: "Upload", tab_camera: "Live Camera",
    drop_text: "Drag & drop a leaf photo here or click to choose",
    start_cam: "Start Camera", capture: "Capture", analyze: "Analyze Leaf",
    placeholder: "Your result will appear here.",
    step1: "Upload or capture a clear photo of one leaf",
    step2: "AI checks quality and detects the disease",
    step3: "See where the disease is, how severe it is, and how to treat it",
    step4: "Listen to the Tamil voice alert",
    retake: "Please retake the photo",
    confidence: "Confidence", severity: "Leaf area affected",
    urgent: "Severe infection! Treat within 24 hours.",
    play_voice: "Play Voice Alert", report: "Report / PDF",
    img_orig: "Original", img_cam: "AI Focus (Grad-CAM)", img_spots: "Diseased Area",
    top3: "Top 3 predictions", symptoms: "Symptoms", organic: "Organic Remedy",
    chemical: "Chemical Remedy", prevention: "Prevention",
    possible: "Possible matches:", analyzing: "Analyzing...",
    cam_error: "Could not open the camera. Allow camera permission or use Upload.",
    server_error: "Something went wrong. Is the Flask server running?",
    dash_title: "Farm Dashboard", clear: "Clear history", clear_confirm: "Delete all scan history?",
    stat_total: "Total scans", stat_healthy: "Healthy", stat_diseased: "Diseased", stat_severe: "Severe",
    chart_diseases: "Most common diseases", chart_levels: "Severity levels", chart_trend: "Severity over time",
    col_date: "Date", col_crop: "Crop", col_disease: "Disease", col_conf: "Confidence", col_sev: "Severity",
    no_scans: "No scans yet.", view: "View",
    lvl_healthy: "Healthy", lvl_mild: "Mild", lvl_moderate: "Moderate", lvl_severe: "Severe",
  },
  ta: {
    nav_scan: "ஸ்கேன்", nav_history: "வரலாறு",
    footer: "AI அறிவுரை ஒரு வழிகாட்டல் மட்டுமே. இரசாயன மருந்து தெளிக்கும் முன் உள்ளூர் வேளாண் அலுவலரை அணுகவும்.",
    hero_title: "AI பயிர் மருத்துவர்",
    hero_sub: "இலையைப் படம் எடுங்கள். நோய், பாதிப்பு அளவு, சிகிச்சை முறை அனைத்தையும் தமிழில் கேளுங்கள்.",
    tab_upload: "பதிவேற்று", tab_camera: "நேரடி கேமரா",
    drop_text: "இலையின் படத்தை இங்கே இழுத்து விடவும் அல்லது தேர்வு செய்ய கிளிக் செய்யவும்",
    start_cam: "கேமராவைத் தொடங்கு", capture: "படம் எடு", analyze: "இலையை ஆய்வு செய்",
    placeholder: "உங்கள் முடிவு இங்கே தோன்றும்.",
    step1: "ஒரு இலையின் தெளிவான படத்தைப் பதிவேற்றவும் அல்லது எடுக்கவும்",
    step2: "AI படத்தின் தரத்தைச் சோதித்து நோயைக் கண்டறியும்",
    step3: "நோய் எங்கே உள்ளது, எவ்வளவு பாதிப்பு, எப்படி சிகிச்சை செய்வது என்று பாருங்கள்",
    step4: "தமிழ் குரல் எச்சரிக்கையைக் கேளுங்கள்",
    retake: "தயவுசெய்து மீண்டும் படம் எடுக்கவும்",
    confidence: "நம்பகத்தன்மை", severity: "பாதிக்கப்பட்ட இலைப் பகுதி",
    urgent: "கடுமையான பாதிப்பு! 24 மணி நேரத்திற்குள் சிகிச்சை அளிக்கவும்.",
    play_voice: "குரல் எச்சரிக்கை", report: "அறிக்கை / PDF",
    img_orig: "அசல் படம்", img_cam: "AI கவனித்த பகுதி", img_spots: "நோய் பாதித்த பகுதி",
    top3: "முதல் 3 கணிப்புகள்", symptoms: "அறிகுறிகள்", organic: "இயற்கை தீர்வு",
    chemical: "இரசாயன தீர்வு", prevention: "தடுப்பு முறைகள்",
    possible: "சாத்தியமான நோய்கள்:", analyzing: "ஆய்வு செய்கிறது...",
    cam_error: "கேமராவைத் திறக்க முடியவில்லை. அனுமதி அளிக்கவும் அல்லது பதிவேற்றம் பயன்படுத்தவும்.",
    server_error: "ஏதோ தவறு நடந்தது. Flask சர்வர் இயங்குகிறதா?",
    dash_title: "பண்ணை டாஷ்போர்டு", clear: "வரலாற்றை அழி", clear_confirm: "அனைத்து ஸ்கேன் வரலாற்றையும் நீக்கவா?",
    stat_total: "மொத்த ஸ்கேன்", stat_healthy: "ஆரோக்கியம்", stat_diseased: "நோய் பாதிப்பு", stat_severe: "கடுமையானது",
    chart_diseases: "அதிகம் காணப்படும் நோய்கள்", chart_levels: "பாதிப்பு நிலைகள்", chart_trend: "காலப்போக்கில் பாதிப்பு",
    col_date: "தேதி", col_crop: "பயிர்", col_disease: "நோய்", col_conf: "நம்பகத்தன்மை", col_sev: "பாதிப்பு",
    no_scans: "இன்னும் ஸ்கேன் எதுவும் இல்லை.", view: "பார்",
    lvl_healthy: "ஆரோக்கியம்", lvl_mild: "லேசானது", lvl_moderate: "மிதமானது", lvl_severe: "கடுமையானது",
  },
};

function getLang() {
  return localStorage.getItem("lang") || "ta";
}

function t(key) {
  return (I18N[getLang()] && I18N[getLang()][key]) || I18N.en[key] || key;
}

function applyLang() {
  const lang = getLang();
  document.documentElement.lang = lang;
  document.body.classList.toggle("lang-ta", lang === "ta");
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  const btn = document.getElementById("langToggle");
  if (btn) btn.textContent = lang === "ta" ? "English" : "தமிழ்";
}

function setLang(lang) {
  localStorage.setItem("lang", lang);
  applyLang();
  if (typeof window.onLangChange === "function") window.onLangChange(lang);
}

document.addEventListener("DOMContentLoaded", () => {
  applyLang();
  const btn = document.getElementById("langToggle");
  if (btn) btn.addEventListener("click", () => setLang(getLang() === "ta" ? "en" : "ta"));
});
