const BROKER_URL = "wss://broker.hivemq.com:8884/mqtt";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const alarmStateEl = document.getElementById("alarm-state");
const liveLogsEl = document.getElementById("live-logs");

function updateStatus(element, text, stateClass) {
  if (!element) return;

  element.textContent = text;
  element.classList.remove(
    "state-safe",
    "state-open",
    "state-warning",
    "state-danger"
  );
  element.classList.add(stateClass);
}

updateStatus(doorStateEl, "FERMÉE", "state-safe");
updateStatus(alarmStateEl, "NORMAL", "state-safe");

const client = mqtt.connect(BROKER_URL, {
  clientId: "Dashboard_Web_" + Math.random().toString(16).substring(2, 8)
});

client.on("connect", () => {
  statusBadge.textContent = "Broker : Connecté (HiveMQ)";
  statusBadge.className = "badge connected";

  addLiveLog("Connexion établie avec le broker MQTT.");

  client.subscribe(TOPIC_CMD, { qos: 1 });

  // Le module realtime_alerts gère PIR et reconnaissance faciale.
  initRealtimeAlerts(client);
});

client.on("close", () => {
  statusBadge.textContent = "Broker : Déconnecté";
  statusBadge.className = "badge disconnected";
});

client.on("message", (topic, message) => {
  if (topic !== TOPIC_CMD) return;

  const payloadStr = message.toString().trim();
  let data = null;

  try {
    data = JSON.parse(payloadStr);
  } catch (e) {
    // Le broker peut recevoir directement OPEN ou ALARM.
  }

  const action = data && data.action ? data.action : payloadStr;

  if (action === "OPEN") {
    updateStatus(doorStateEl, "OUVERTE", "state-open");
    addLiveLog("Commande exécutée : Ouverture de la porte.");

    setTimeout(() => {
      updateStatus(doorStateEl, "FERMÉE", "state-safe");
    }, 4000);

  } else if (action === "ALARM") {
    updateStatus(alarmStateEl, "ALERTE ACTIVE", "state-danger");
    addLiveLog("ALERTE : Sirène déclenchée !");
  } else {
    addLiveLog(`Message reçu [${topic}] : ${payloadStr}`);
  }
});

function sendDoorCommand(actionType) {
  if (!client.connected) {
    alert("Le broker MQTT n'est pas connecté !");
    return;
  }

  client.publish(TOPIC_CMD, actionType, { qos: 1 });
  addLiveLog(`Commande envoyée : ${actionType}`);
}

function addLiveLog(text) {
  if (!liveLogsEl) return;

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
