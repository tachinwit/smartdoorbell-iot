const API_BASE_URL = "http://127.0.0.1:5000";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";

const mqttStatusEl = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const liveLogsEl = document.getElementById("live-logs");

const cfg = window.MQTT_CONFIG || {
  brokerUrl: "wss://ge11fedf.aka.eu-central-1.emqxsl.com:8084/mqtt",
  username: "dashboard_user",
  password: "",
};

const client = mqtt.connect(cfg.brokerUrl, {
  username: cfg.username,
  password: cfg.password,
  clean: true,
  reconnectPeriod: 2000,
});

client.on("connect", () => {
  if (mqttStatusEl) {
    mqttStatusEl.textContent = "Broker : Connecté (EMQX TLS)";
    mqttStatusEl.className = "badge connected";
  }
  client.subscribe(TOPIC_CMD, { qos: 1 });
  if (typeof initRealtimeAlerts === "function") {
    initRealtimeAlerts(client);
  }
});

client.on("close", () => {
  if (mqttStatusEl) {
    mqttStatusEl.textContent = "Broker : Déconnecté";
    mqttStatusEl.className = "badge disconnected";
  }
});

client.on("message", (topic, message) => {
  if (topic !== TOPIC_CMD) return;
  let action = message.toString().trim();
  try {
    const parsed = JSON.parse(action);
    if (parsed && parsed.action) action = parsed.action;
  } catch (e) {}

  if (action === "OPEN" && doorStateEl) {
    doorStateEl.textContent = "OUVERTE (90°)";
    doorStateEl.style.color = "#16a34a";
    setTimeout(() => {
      doorStateEl.textContent = "FERMÉE";
      doorStateEl.style.color = "";
    }, 4000);
  } else if (action === "ALARM" && doorStateEl) {
    doorStateEl.textContent = "VERROUILLÉE + ALARME";
    doorStateEl.style.color = "#dc2626";
    setTimeout(() => {
      doorStateEl.textContent = "FERMÉE";
      doorStateEl.style.color = "";
    }, 4000);
  }
});

// Envoi des commandes manuelles avec horodatage Unix anti-rejeu (ts)
window.sendDoorCommand = function (action) {
  if (!client || !client.connected) {
    alert("Broker MQTT non connecté.");
    return;
  }

  const payload = JSON.stringify({
    action: action,
    ts: Math.floor(Date.now() / 1000),
  });

  client.publish(TOPIC_CMD, payload, { qos: 1 });

  if (liveLogsEl) {
    const li = document.createElement("li");
    li.textContent = `[${new Date().toLocaleTimeString()}] Commande manuelle envoyée : ${action}`;
    liveLogsEl.prepend(li);
  }
};