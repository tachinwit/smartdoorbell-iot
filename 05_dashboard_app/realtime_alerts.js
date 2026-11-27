const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";

// Dossier ou Python enregistre les captures (a adapter si un serveur statique est ajoute)
const IMAGE_BASE_PATH = "http://localhost:8001/04_ia_python/captures/";

// Duree d'affichage de la banniere visiteur (ms)
const BANNER_DURATION = 8000;

function initRealtimeAlerts(client) {
  const banner = document.getElementById("visitor-banner");
  const bannerName = document.getElementById("visitor-banner-name");
  const bannerTime = document.getElementById("visitor-banner-time");
  const bannerPhoto = document.getElementById("visitor-banner-photo");
  const bannerStatus = document.getElementById("visitor-banner-status");
  const liveLogsEl = document.getElementById("live-logs");
  const pirStateEl = document.getElementById("pir-state");
  const visitorStateEl = document.getElementById("visitor-state");
  const latestCameraImage = document.getElementById("latest-camera-image");
  const latestCameraMessage = document.getElementById("latest-camera-message");
  const latestCameraTime = document.getElementById("latest-camera-time");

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
      pirStateEl.textContent = "MOUVEMENT DETECTE";
      setTimeout(() => { pirStateEl.textContent = "CALME"; }, 4000);
    }
    addLog("Capteur PIR : approche detectee devant la porte.");
  }

  function handleRecognition(data) {
    if (!data) return;
    const name = data.visitor && data.visitor !== "unknown" ? data.visitor : "Visiteur Inconnu";
    const authorized = data.authorized === true;
    const now = new Date();

    if (visitorStateEl) {
      visitorStateEl.textContent = authorized ? `${name} (Autorise)` : `${name} (Intrus)`;
    }

    showBanner(name, authorized, now, data.image);
    updateLatestCapture(data.image, name, now);
    addLog(`IA Vision : ${name} - ${authorized ? "Acces autorise" : "Acces refuse"}`);
  }

  function showBanner(name, authorized, date, imageFile) {
    if (!banner) return;
    banner.classList.remove("hidden", "authorized", "denied");
    banner.classList.add(authorized ? "authorized" : "denied");

    if (bannerName) bannerName.textContent = name;
    if (bannerTime) bannerTime.textContent = date.toLocaleTimeString();
    if (bannerStatus) bannerStatus.textContent = authorized ? "Acces autorise" : "Acces refuse";

    if (bannerPhoto) {
      if (imageFile) {
        bannerPhoto.src = IMAGE_BASE_PATH + imageFile;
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
  function updateLatestCapture(imageFile, name, date) {
  if (!latestCameraImage || !imageFile) return;

  latestCameraImage.onload = () => {
    latestCameraImage.classList.remove("hidden");
    if (latestCameraMessage) {
      latestCameraMessage.textContent = `Dernière capture : ${name}`;
    }
  };

  latestCameraImage.onerror = () => {
    latestCameraImage.classList.add("hidden");
    if (latestCameraMessage) {
      latestCameraMessage.textContent = "Impossible de charger la capture.";
    }
  };

  latestCameraImage.src =
    IMAGE_BASE_PATH + encodeURIComponent(imageFile) + "?t=" + Date.now();

  if (latestCameraTime) {
    latestCameraTime.textContent = date.toLocaleString();
  }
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