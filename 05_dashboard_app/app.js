const BROKER_URL = "wss://broker.hivemq.com:8884/mqtt";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const liveLogsEl = document.getElementById("live-logs");

const client = mqtt.connect(BROKER_URL);

client.on("connect", () => {
  statusBadge.textContent = "Broker : Connecté (HiveMQ)";
  statusBadge.className = "badge connected";
  addLiveLog("Connexion établie avec le broker MQTT (HiveMQ).");

  client.subscribe(TOPIC_CMD, { qos: 1 });
  if (typeof initRealtimeAlerts === "function") {
    initRealtimeAlerts(client);
  }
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
  } catch (e) {}

  const action = (data && data.action) ? data.action : payloadStr;
  const decisionCard = document.getElementById("decision-card");
  const decisionAccessMode = document.getElementById("decision-access-mode");

  if (action === "OPEN") {
    doorStateEl.textContent = "OUVERTE";
    if (decisionCard) decisionCard.style.border = "2px solid #16a34a";
    if (decisionAccessMode) {
      decisionAccessMode.innerHTML = "<strong style='color:#16a34a;'>Porte ouverte (Accès validé)</strong>";
    }
    addLiveLog("Commande exécutée : Ouverture de la porte (Wokwi + Jumeau 3D).");
    setTimeout(() => { doorStateEl.textContent = "FERMÉE"; }, 4000);
  } else if (action === "ALARM") {
    doorStateEl.textContent = "ALERTE ACTIVE";
    if (decisionCard) decisionCard.style.border = "2px solid #dc2626";
    if (decisionAccessMode) {
      decisionAccessMode.innerHTML = "<strong style='color:#dc2626;'>Alarme déclenchée (Accès refusé)</strong>";
    }
    addLiveLog("ALERTE : Sirène déclenchée (Wokwi + Jumeau 3D) !");
    setTimeout(() => { doorStateEl.textContent = "FERMÉE"; }, 4000);
  }
});

function sendDoorCommand(actionType) {
  if (!client.connected) {
    alert("Le broker MQTT n'est pas connecté !");
    return;
  }
  client.publish(TOPIC_CMD, actionType, { qos: 1 });
  addLiveLog(`Décision utilisateur envoyée : ${actionType}`);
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