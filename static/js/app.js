// Scan page: upload / webcam capture -> /predict -> show results + play the voice alert.
const $ = (id) => document.getElementById(id);

let selectedFile = null; // File from upload
let capturedDataUrl = null; // base64 image from webcam
let stream = null;
let lastResult = null; // last /predict response (re-rendered when the language changes)

// ------------------------------------------------------------ upload
const dropZone = $("dropZone");
const fileInput = $("fileInput");

fileInput.addEventListener("change", (e) => {
  if (e.target.files[0]) useFile(e.target.files[0]);
});
["dragenter", "dragover"].forEach((ev) =>
  dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.add("drag"); })
);
["dragleave", "drop"].forEach((ev) =>
  dropZone.addEventListener(ev, (e) => { e.preventDefault(); dropZone.classList.remove("drag"); })
);
dropZone.addEventListener("drop", (e) => {
  if (e.dataTransfer.files[0]) useFile(e.dataTransfer.files[0]);
});

function useFile(file) {
  selectedFile = file;
  capturedDataUrl = null;
  showPreview(URL.createObjectURL(file));
}

function showPreview(src) {
  $("preview").src = src;
  $("previewWrap").classList.remove("d-none");
  $("analyzeBtn").disabled = false;
}

// ------------------------------------------------------------ webcam
$("startCam").addEventListener("click", async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment", width: { ideal: 1280 }, height: { ideal: 960 } },
    });
    $("video").srcObject = stream;
    $("captureBtn").disabled = false;
  } catch (err) {
    alert(t("cam_error"));
  }
});

$("captureBtn").addEventListener("click", () => {
  const video = $("video");
  const canvas = $("canvas");
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  canvas.getContext("2d").drawImage(video, 0, 0);
  capturedDataUrl = canvas.toDataURL("image/jpeg", 0.92);
  selectedFile = null;
  showPreview(capturedDataUrl);
});

// stop the camera when leaving the camera tab
document.querySelectorAll('[data-bs-toggle="pill"]').forEach((btn) =>
  btn.addEventListener("shown.bs.tab", (e) => {
    if (e.target.id !== "cameraTabBtn" && stream) {
      stream.getTracks().forEach((tr) => tr.stop());
      stream = null;
      $("captureBtn").disabled = true;
    }
  })
);

// ------------------------------------------------------------ analyze
$("analyzeBtn").addEventListener("click", async () => {
  const form = new FormData();
  if (selectedFile) form.append("image", selectedFile);
  else if (capturedDataUrl) form.append("image_b64", capturedDataUrl);
  else return;
  const scanLang = getLang();
  form.append("lang", scanLang);

  setLoading(true);
  try {
    const res = await fetch("/predict", { method: "POST", body: form });
    const data = await res.json();
    data.voice_lang = scanLang; // language the voice alert was generated in
    lastResult = data;
    render(data);
    playVoice(data);
  } catch (err) {
    showReject(t("server_error"));
  } finally {
    setLoading(false);
  }
});

function setLoading(on) {
  $("analyzeBtn").disabled = on;
  $("analyzeSpinner").classList.toggle("d-none", !on);
}

// ------------------------------------------------------------ render
function render(data) {
  $("placeholder").classList.add("d-none");
  $("rejectBox").classList.add("d-none");
  $("result").classList.add("d-none");

  if (data.status === "rejected" || data.status === "uncertain" || data.status === "error") {
    showReject(data.message, data.top3);
    return;
  }

  const lang = getLang();
  const info = data.info;
  $("resCrop").textContent = `${t("col_crop")}: ${info.crop[lang]}`;
  $("resDisease").textContent = info.disease[lang];
  $("resPathogen").textContent = info.healthy ? "" : info.pathogen;

  const levelColors = { healthy: "bg-success", mild: "bg-info", moderate: "bg-warning text-dark", severe: "bg-danger" };
  $("resLevel").className = `badge fs-6 ${levelColors[data.level]}`;
  $("resLevel").textContent = t("lvl_" + data.level);

  $("confBar").style.width = data.confidence + "%";
  $("confBar").textContent = data.confidence + "%";
  const sevBar = $("sevBar");
  sevBar.style.width = Math.max(data.severity, 3) + "%";
  sevBar.textContent = data.severity + "%";
  sevBar.className = "progress-bar " + (levelColors[data.level] || "bg-success");

  $("urgentBox").classList.toggle("d-none", data.level !== "severe");

  $("imgOrig").src = data.images.original;
  $("imgCam").src = data.images.gradcam;
  $("imgSpots").src = data.images.spots;

  $("top3").innerHTML = top3Html(data.top3);

  $("txtSymptoms").textContent = info.symptoms[lang];
  $("txtOrganic").textContent = info.organic[lang];
  $("txtChemical").textContent = info.chemical[lang];
  $("txtPrevention").textContent = info.prevention[lang];

  $("reportBtn").href = `/report/${data.scan_id}?lang=${lang}`;
  $("result").classList.remove("d-none");
}

function top3Html(top3) {
  if (!top3) return "";
  const lang = getLang();
  return top3
    .map(
      (p) => `
      <div class="mb-2">
        <div class="d-flex justify-content-between small"><span>${p.crop[lang]} – ${p.disease[lang]}</span><strong>${p.confidence}%</strong></div>
        <div class="progress" style="height: 8px"><div class="progress-bar bg-success" style="width:${p.confidence}%"></div></div>
      </div>`
    )
    .join("");
}

function showReject(message, top3) {
  $("placeholder").classList.add("d-none");
  $("result").classList.add("d-none");
  $("rejectMsg").textContent = message;
  $("rejectTop3").innerHTML = top3 ? `<div class="fw-semibold mb-1">${t("possible")}</div>` + top3Html(top3) : "";
  $("rejectBox").classList.remove("d-none");
}

// ------------------------------------------------------------ voice
function playVoice(data) {
  if (!data) return;
  const audio = $("audio");
  if (data.audio_url) {
    audio.src = data.audio_url;
    audio.play().catch(() => speakInBrowser(data.speak_text));
  } else {
    speakInBrowser(data.speak_text); // gTTS failed (offline) -> browser speech engine
  }
}

function speakInBrowser(text) {
  if (!text || !("speechSynthesis" in window)) return;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = /[஀-௿]/.test(text) ? "ta-IN" : "en-IN";
  speechSynthesis.cancel();
  speechSynthesis.speak(u);
}

$("playBtn").addEventListener("click", async () => {
  if (!lastResult || !lastResult.scan_id) return;
  const lang = getLang();
  // voice was generated in the language used at scan time; fetch the other language if it changed
  if (lastResult.voice_lang !== lang) {
    const res = await fetch(`/speak/${lastResult.scan_id}?lang=${lang}`);
    const v = await res.json();
    lastResult.audio_url = v.audio_url;
    lastResult.speak_text = v.speak_text;
    lastResult.voice_lang = lang;
  }
  playVoice(lastResult);
});

// re-render results when the user switches Tamil / English
window.onLangChange = () => {
  if (lastResult) render(lastResult);
};
