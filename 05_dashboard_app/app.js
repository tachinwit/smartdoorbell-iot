const BROKER_URL = "wss://broker.hivemq.com:8884/mqtt";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";
const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const pirStateEl = document.getElementById("pir-state");
const visitorStateEl = document.getElementById("visitor-state");
const liveLogsEl = document.getElementById("live-logs");

// Connexion au broker MQTT via WebSockets
const client = mqtt.connect(BROKER_URL);

client.on("connect", () => {
  statusBadge.textContent = "Broker : Connecté (HiveMQ)";
  statusBadge.className = "badge connected";
  addLiveLog("Connexion établie avec le broker MQTT.");

  client.subscribe([TOPIC_APPROACH, TOPIC_RECOGNITION, TOPIC_CMD]);
});

client.on("close", () => {
  statusBadge.textContent = "Broker : Déconnecté";
  statusBadge.className = "badge disconnected";
});

client.on("message", (topic, message) => {
  const payloadStr = message.toString().trim();
  let data = null;

  try {
    data = JSON.parse(payloadStr);
  } catch (e) {
    // Le message est une chaîne brute (ex: "OPEN" ou "ALARM")
  }

  if (topic === TOPIC_APPROACH) {
    pirStateEl.textContent = "MOUVEMENT DÉTECTÉ";
    addLiveLog("Capteur PIR : approche détectée devant la porte.");
    setTimeout(() => { pirStateEl.textContent = "CALME"; }, 4000);
    return;
  }

  if (topic === TOPIC_RECOGNITION && data) {
    const name = data.visitor || "Inconnu";
    visitorStateEl.textContent = data.authorized ? `${name} (Autorisé)` : `${name} (Intrus)`;
    addLiveLog(`IA Vision : ${name} — ${data.authorized ? "Accès autorisé" : "Accès refusé"}`);
    return;
  }

  if (topic === TOPIC_CMD) {
    const action = (data && data.action) ? data.action : payloadStr;

    if (action === "OPEN") {
      doorStateEl.textContent = "OUVERTE";
      visitorStateEl.textContent = "Islam (Autorisé)";
      addLiveLog("Commande exécutée : Ouverture de la porte.");
      setTimeout(() => { doorStateEl.textContent = "FERMÉE"; }, 4000);
    } else if (action === "ALARM") {
      doorStateEl.textContent = "ALERTE ACTIVE";
      visitorStateEl.textContent = "Inconnu (Intrus)";
      addLiveLog("ALERTE : Sirène déclenchée !");
    } else {
      addLiveLog(`Message brut [${topic}] : ${payloadStr}`);
    }
  }
});

// Envoi des commandes manuelles depuis les boutons du Dashboard
function sendDoorCommand(actionType) {
  if (!client.connected) {
    alert("Le broker MQTT n'est pas connecté !");
    return;
  }

  client.publish(TOPIC_CMD, actionType);
  console.log("Commande publiée :", actionType);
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