
const BROKER_URL = "ws://localhost:9001";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";
const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const pirStateEl = document.getElementById("pir-state");
const visitorStateEl = document.getElementById("visitor-state");
const alarmStateEl = document.getElementById("alarm-state");
const liveLogsEl = document.getElementById("live-logs");

// Mise à jour visuelle des indicateurs
function updateStatus(element, text, stateClass) {
  element.textContent = text;

  element.classList.remove(
    "state-safe",
    "state-open",
    "state-warning",
    "state-danger"
  );

  element.classList.add(stateClass);
}

// États initiaux
updateStatus(doorStateEl, "FERMÉE", "state-safe");
updateStatus(pirStateEl, "CALME", "state-safe");
updateStatus(visitorStateEl, "Aucun", "state-safe");
updateStatus(alarmStateEl, "NORMAL", "state-safe");

// Connexion au broker Mosquitto via WebSockets
const client = mqtt.connect(BROKER_URL, {
  clientId: "Dashboard_Web_" + Math.random().toString(16).substring(2, 8)
});

client.on("connect", () => {
  statusBadge.textContent = "Broker : Connecté (localhost:9001)";
  statusBadge.className = "badge connected";

  addLiveLog("Connexion établie avec Mosquitto local.");

  client.subscribe([TOPIC_APPROACH, TOPIC_RECOGNITION, TOPIC_CMD]);
});

client.on("close", () => {
  statusBadge.textContent = "Broker : Déconnecté";
  statusBadge.className = "badge disconnected";
});

client.on("message", (topic, message) => {
  const payloadStr = message.toString();

  try {
    const data = JSON.parse(payloadStr);

    // 1. Détection de mouvement par le capteur PIR
    if (topic === TOPIC_APPROACH) {
      updateStatus(
        pirStateEl,
        "MOUVEMENT DÉTECTÉ",
        "state-warning"
      );

      addLiveLog("Capteur PIR : approche détectée devant la porte.");

      setTimeout(() => {
        updateStatus(pirStateEl, "CALME", "state-safe");
      }, 4000);
    }

    // 2. Reconnaissance faciale par l'IA
    if (topic === TOPIC_RECOGNITION) {
      const name = data.visitor || "Inconnu";

      if (data.authorized) {
        updateStatus(
          visitorStateEl,
          `${name} (Autorisé)`,
          "state-safe"
        );

        addLiveLog(`IA Vision : ${name} — Accès autorisé.`);
      } else {
        updateStatus(
          visitorStateEl,
          `${name} (Intrus)`,
          "state-danger"
        );

        updateStatus(
          alarmStateEl,
          "ALERTE ACTIVE",
          "state-danger"
        );

        addLiveLog(`IA Vision : ${name} — Accès refusé !`);
        addLiveLog("ALERTE : Intrusion détectée !");
      }
    }

    // 3. Commandes de la porte et du système d'alarme
    if (topic === TOPIC_CMD) {

      if (data.action === "OPEN") {
        updateStatus(doorStateEl, "OUVERTE", "state-open");

        addLiveLog("Commande exécutée : Ouverture de la porte.");

        setTimeout(() => {
          updateStatus(doorStateEl, "FERMÉE", "state-safe");
        }, 4000);

      } else if (data.action === "ALARM") {
        updateStatus(
          alarmStateEl,
          "ALERTE ACTIVE",
          "state-danger"
        );

        addLiveLog("ALERTE : Sirène déclenchée !");
      }
    }

  } catch (e) {
    addLiveLog(`Message brut [${topic}] : ${payloadStr}`);
  }
});

// Envoi des commandes manuelles depuis le Dashboard
function sendDoorCommand(actionType) {
  if (!client.connected) {
    alert("Le broker Mosquitto n'est pas connecté sur ws://localhost:9001 !");
    return;
  }

  const payload = JSON.stringify({
    action: actionType,
    source: "dashboard_web"
  });

  client.publish(TOPIC_CMD, payload);

  console.log("Commande publiée :", payload);
}

// Ajout d'un événement dans le journal
function addLiveLog(text) {
  if (
    liveLogsEl.children.length === 1 &&
    liveLogsEl.children[0].textContent.includes("En attente")
  ) {
    liveLogsEl.innerHTML = "";
  }

  const li = document.createElement("li");
  const time = new Date().toLocaleTimeString();

  li.textContent = `[${time}] ${text}`;

  liveLogsEl.prepend(li);
}
