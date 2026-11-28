
// =====================================
// CONFIGURATION MQTT
// =====================================

const BROKER_URL = "wss://broker.hivemq.com:8884/mqtt";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";

// =====================================
// ELEMENTS HTML
// =====================================

const statusBadge = document.getElementById("mqtt-status");
const doorStateEl = document.getElementById("door-state");
const pirStateEl = document.getElementById("pir-state");
const visitorStateEl = document.getElementById("visitor-state");
const liveLogsEl = document.getElementById("live-logs");

// =====================================
// CONNEXION MQTT
// =====================================

const client = mqtt.connect(BROKER_URL);

let realtimeAlertsInitialized = false;

client.on("connect", () => {

    statusBadge.textContent = "Broker : Connecté (HiveMQ)";
    statusBadge.className = "badge connected";

    addLiveLog("Connexion établie avec le broker MQTT.");

    client.subscribe(TOPIC_CMD);

    // Initialiser les alertes temps réel une seule fois
    if (!realtimeAlertsInitialized) {
        initRealtimeAlerts(client);
        realtimeAlertsInitialized = true;
    }
});

client.on("close", () => {

    statusBadge.textContent = "Broker : Déconnecté";
    statusBadge.className = "badge disconnected";

});

// =====================================
// RECEPTION DES MESSAGES MQTT
// =====================================

client.on("message", (topic, message) => {

    const payloadStr = message.toString().trim();
    let data = null;

    try {
        data = JSON.parse(payloadStr);
    } catch (e) {
        // Message brut : OPEN ou ALARM
    }

    if (topic === TOPIC_CMD) {

        const action = (data && data.action)
            ? data.action
            : payloadStr;

        if (action === "OPEN") {

            doorStateEl.textContent = "OUVERTE";

            addLiveLog("Commande exécutée : Ouverture de la porte.");

            setTimeout(() => {
                doorStateEl.textContent = "FERMÉE";
            }, 4000);

        } else if (action === "ALARM") {

            doorStateEl.textContent = "ALERTE ACTIVE";

            addLiveLog("ALERTE : Sirène déclenchée !");

            // Afficher la bannière rouge
            showAlarm();

        } else {

            addLiveLog(`Message brut [${topic}] : ${payloadStr}`);

        }
    }
});

// =====================================
// ENVOI DES COMMANDES MQTT
// =====================================

function sendDoorCommand(actionType) {

    if (!client.connected) {
        alert("Le broker MQTT n'est pas connecté !");
        return;
    }

    client.publish(TOPIC_CMD, actionType);

    console.log("Commande publiée :", actionType);
}

// =====================================
// JOURNAL DES EVENEMENTS (LOGS)
// =====================================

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

// =====================================
// KPI : STATISTIQUES DU DASHBOARD
// =====================================

const API_URL = "http://127.0.0.1:5000/api/logs";

async function updateKPIs() {

    try {

        const response = await fetch(API_URL);

        if (!response.ok) {
            throw new Error("Erreur lors du chargement des statistiques");
        }

        const logs = await response.json();

        const total = logs.length;

        const authorized = logs.filter(
            log => log.status === "authorized"
        ).length;

        const intrusions = logs.filter(
            log => log.status !== "authorized"
        ).length;

        document.getElementById("kpi-total").textContent = total;

        document.getElementById("kpi-authorized").textContent = authorized;

        document.getElementById("kpi-intrusions").textContent = intrusions;

    } catch (error) {

        console.error("Erreur KPI :", error);

    }
}

// Actualisation au chargement puis toutes les 5 secondes

updateKPIs();

setInterval(updateKPIs, 5000);

// =====================================
// GESTION DE L'ALERTE VISUELLE
// =====================================

function showAlarm() {

    const alarmBanner = document.getElementById("alarm-banner");

    if (alarmBanner) {
        alarmBanner.classList.remove("hidden");
    }

}

// =====================================
// ACQUITTER L'ALERTE
// =====================================

function acknowledgeAlarm() {

    const alarmBanner = document.getElementById("alarm-banner");

    if (alarmBanner) {
        alarmBanner.classList.add("hidden");
    }

    addLiveLog("Alerte visuelle acquittée par l'utilisateur.");

}
