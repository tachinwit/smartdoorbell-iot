const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";

const IMAGE_BASE_PATH = "http://127.0.0.1:5000/captures/";
const BANNER_DURATION = 8000;

function initRealtimeAlerts(client) {
  const banner = document.getElementById("visitor-banner");
  const bannerName = document.getElementById("visitor-banner-name");
  const bannerTime = document.getElementById("visitor-banner-time");
  const bannerPhoto = document.getElementById("visitor-banner-photo");
  const bannerStatus = document.getElementById("visitor-banner-status");

  const cameraPhoto = document.getElementById("door-camera-photo");
  const cameraPlaceholder = document.getElementById("door-camera-placeholder");
  const decisionVisitorName = document.getElementById("decision-visitor-name");
  const decisionAccessMode = document.getElementById("decision-access-mode");
  const decisionCard = document.getElementById("decision-card");

  const liveLogsEl = document.getElementById("live-logs");
  const pirStateEl = document.getElementById("pir-state");
  const visitorStateEl = document.getElementById("visitor-state");

  let hideTimer = null;

  client.subscribe([TOPIC_APPROACH, TOPIC_RECOGNITION], { qos: 1 });

  client.on("message", (topic, message) => {
    const payloadStr = message.toString().trim();
    let data = null;
    try {
      data = JSON.parse(payloadStr);
    } catch (e) {
      return;
    }

    if (topic === TOPIC_APPROACH) {
      handleApproach(data);
    } else if (topic === TOPIC_RECOGNITION) {
      handleRecognition(data);
    }
  });

  function handleApproach(data) {
    if (!data || data.event !== "approach") return;
    if (pirStateEl) {
      pirStateEl.textContent = "MOUVEMENT DÉTECTÉ";
      setTimeout(() => { pirStateEl.textContent = "CALME"; }, 4000);
    }
    if (decisionVisitorName) {
      decisionVisitorName.textContent = "Capture caméra en cours...";
    }
    if (decisionAccessMode) {
      decisionAccessMode.textContent = "Analyse faciale en cours...";
    }
    addLog("Capteur PIR : approche détectée — ouverture caméra...");
  }

  function handleRecognition(data) {
    if (!data) return;
    const isAuthorized = data.authorized === true;
    const name = (data.visitor && data.visitor !== "unknown" && data.visitor !== "Inconnu")
      ? data.visitor
      : "Visiteur Inconnu";
    const now = new Date();
    const photoUrl = data.image ? `${IMAGE_BASE_PATH}${data.image}?t=${Date.now()}` : "";

    if (visitorStateEl) {
      visitorStateEl.textContent = isAuthorized ? `${name} (Autorisé)` : `${name} (Non reconnu)`;
    }

    if (cameraPhoto && cameraPlaceholder) {
      if (photoUrl) {
        cameraPhoto.src = photoUrl;
        cameraPhoto.style.display = "block";
        cameraPlaceholder.style.display = "none";
      } else {
        cameraPhoto.style.display = "none";
        cameraPlaceholder.style.display = "block";
      }
    }

    if (decisionVisitorName) {
      decisionVisitorName.textContent = isAuthorized ? `${name} (Reconnu)` : "Personne non reconnue";
    }

    if (decisionAccessMode && decisionCard) {
      if (isAuthorized) {
        decisionAccessMode.innerHTML = "<strong style='color:#16a34a;'>Accès direct autorisé (Ouverture automatique)</strong>";
        decisionCard.style.border = "2px solid #16a34a";
      } else {
        decisionAccessMode.innerHTML = "<strong style='color:#d97706;'>Pas d'accès direct — Décision requise (Ouvrir ou Alarme)</strong>";
        decisionCard.style.border = "2px solid #d97706";
      }
    }

    showBanner(name, isAuthorized, now, photoUrl);
    addLog(
      isAuthorized
        ? `IA Vision : ${name} reconnu — Accès direct accordé.`
        : `IA Vision : Visiteur inconnu détecté — En attente de décision utilisateur.`
    );
  }

  function showBanner(name, authorized, date, photoUrl) {
    if (!banner) return;
    banner.classList.remove("hidden", "authorized", "denied");
    banner.classList.add(authorized ? "authorized" : "denied");

    if (bannerName) bannerName.textContent = name;
    if (bannerTime) bannerTime.textContent = date.toLocaleTimeString();
    if (bannerStatus) {
      bannerStatus.textContent = authorized
        ? "Accès direct autorisé"
        : "Inconnu — Action requise";
    }

    if (bannerPhoto) {
      if (photoUrl) {
        bannerPhoto.src = photoUrl;
        bannerPhoto.alt = `Photo de ${name}`;
        bannerPhoto.classList.remove("hidden");
        bannerPhoto.onerror = () => { bannerPhoto.classList.add("hidden"); };
      } else {
        bannerPhoto.classList.add("hidden");
      }
    }

    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(() => { banner.classList.add("hidden"); }, BANNER_DURATION);
  }

  function addLog(text) {
    if (!liveLogsEl) return;
    if (liveLogsEl.children.length === 1 && liveLogsEl.children[0].textContent.includes("En attente")) {
      liveLogsEl.innerHTML = "";
    }
    const li = document.createElement("li");
    const time = new Date().toLocaleTimeString();
    li.textContent = `[${time}] ${text}`;
    liveLogsEl.prepend(li);
  }
}