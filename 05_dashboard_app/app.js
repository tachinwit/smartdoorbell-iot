const BROKER_URL = "ws://localhost:9001";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";
const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const pirStateEl = document.getElementById("pir-state");
const visitorStateEl = document.getElementById("visitor-state");
const liveLogsEl = document.getElementById("live-logs");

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

    if (topic === TOPIC_APPROACH) {
      pirStateEl.textContent = "MOUVEMENT DÉTECTÉ";
      addLiveLog("Capteur PIR : approche détectée devant la porte.");
      setTimeout(() => { pirStateEl.textContent = "CALME"; }, 4000);
    }

    if (topic === TOPIC_RECOGNITION) {
      const name = data.visitor || "Inconnu";
      visitorStateEl.textContent = data.authorized ? `${name} (Autorisé)` : `${name} (Intrus)`;
      addLiveLog(`IA Vision : ${name} — ${data.authorized ? "Accès autorisé" : "Accès refusé"}`);
    }

    if (topic === TOPIC_CMD) {
      if (data.action === "OPEN") {
        doorStateEl.textContent = "OUVERTE";
        addLiveLog("Commande exécutée : Ouverture de la porte.");
        setTimeout(() => { doorStateEl.textContent = "FERMÉE"; }, 4000);
      } else if (data.action === "ALARM") {
        doorStateEl.textContent = "ALERTE ACTIVE";
        addLiveLog("ALERTE : Sirène déclenchée !");
      }
    }
  } catch (e) {
    addLiveLog(`Message brut [${topic}] : ${payloadStr}`);
  }
});

// Envoi des commandes manuelles depuis les boutons du Dashboard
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

function addLiveLog(text) {
  if (liveLogsEl.children.length === 1 && liveLogsEl.children[0].textContent.includes("En attente")) {
    liveLogsEl.innerHTML = "";
  }
  const li = document.createElement("li");
  const time = new Date().toLocaleTimeString();
  li.textContent = `[${time}] ${text}`;
  liveLogsEl.prepend(li);
}
