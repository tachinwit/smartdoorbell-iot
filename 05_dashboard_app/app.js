const BROKER_URL = "wss://broker.hivemq.com:8884/mqtt";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";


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

  client.subscribe(TOPIC_CMD);
  initRealtimeAlerts(client);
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

 
  if (topic === TOPIC_CMD) {
    const action = (data && data.action) ? data.action : payloadStr;

    if (action === "OPEN") {
      doorStateEl.textContent = "OUVERTE";
      addLiveLog("Commande exécutée : Ouverture de la porte.");
      setTimeout(() => { doorStateEl.textContent = "FERMÉE"; }, 4000);
    } else if (action === "ALARM") {
      doorStateEl.textContent = "ALERTE ACTIVE";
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
// HISTORIQUE PERSISTANT DEPUIS SQLITE

const API_BASE_URL = "http://127.0.0.1:5000";

const historyBody = document.getElementById("history-table-body");
const historyMessage = document.getElementById("history-message");

// Charger l'historique depuis l'API Flask
async function loadAccessHistory() {
  try {
    const response = await fetch(`${API_BASE_URL}/api/logs`);

    if (!response.ok) {
      throw new Error(`Erreur HTTP : ${response.status}`);
    }

    const logs = await response.json();

    historyBody.innerHTML = "";

    if (logs.length === 0) {
      historyMessage.textContent = "Aucun passage enregistré pour le moment.";
      historyBody.innerHTML = `
        <tr>
          <td colspan="5">Aucun historique disponible.</td>
        </tr>
      `;
      return;
    }

    historyMessage.textContent = `${logs.length} passage(s) enregistré(s).`;

    logs.forEach(log => {
      const tr = document.createElement("tr");

      // Photo
      const photoCell = document.createElement("td");

      if (log.photo_url) {
        const img = document.createElement("img");
        img.src = `${API_BASE_URL}${log.photo_url}`;
        img.alt = "Photo du visiteur";
        img.width = 65;
        img.height = 65;
        img.style.objectFit = "cover";
        img.style.borderRadius = "8px";
        photoCell.appendChild(img);
      } else {
        photoCell.textContent = "Aucune photo";
      }

      // Nom
      const nameCell = document.createElement("td");
      nameCell.textContent = log.visitor_name || "Inconnu";

      // Statut
      const statusCell = document.createElement("td");
      statusCell.textContent = log.status || "unknown";

      // Score LBPH
      const scoreCell = document.createElement("td");
      scoreCell.textContent =
        log.score !== null && log.score !== undefined
          ? Number(log.score).toFixed(2)
          : "Non disponible";

      // Date et heure
      const dateCell = document.createElement("td");
      dateCell.textContent = log.timestamp || "--";

      tr.append(photoCell, nameCell, statusCell, scoreCell, dateCell);
      historyBody.appendChild(tr);
    });

  } catch (error) {
    console.error("Erreur lors du chargement de l'historique :", error);
    historyMessage.textContent =
      "Impossible de charger l'historique. Vérifiez que l'API Flask fonctionne.";

    historyBody.innerHTML = `
      <tr>
        <td colspan="5">Erreur de connexion à l'API.</td>
      </tr>
    `;
  }
}

// Charger dès l'ouverture du Dashboard
loadAccessHistory();

// Actualiser automatiquement toutes les 10 secondes
setInterval(loadAccessHistory, 10000);