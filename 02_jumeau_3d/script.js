import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { MQTT_CONFIG } from "./config.js";

// --- CONFIGURATION MQTT EMQX CLOUD ---
const BROKER_URL = "wss://ge11fedf.aka.eu-central-1.emqxsl.com:8084/mqtt";
const MQTT_OPTIONS = {
  username: "dashboard_user",
  password: "dashboarddash", 
  clean: true,
  reconnectPeriod: 2000
};
mqtt.connect(MQTT_CONFIG.brokerUrl, { username: MQTT_CONFIG.username, password: MQTT_CONFIG.password, clean: true })
const TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const TOPIC_RECOGNITION = "smartdoorbell/uca/home/door/recognition";
const TOPIC_CMD = "smartdoorbell/uca/home/door/cmd";

// --- ÉLÉMENTS HUD ---
const mqttBadge = document.getElementById("mqtt-badge");
const hudDoor = document.getElementById("hud-door");
const hudPir = document.getElementById("hud-pir");
const hudVisitor = document.getElementById("hud-visitor");
const hudLed = document.getElementById("hud-led");
const hudLog = document.getElementById("hud-log");

// --- SCÈNE THREE.JS ---
const container = document.getElementById("canvas-container");
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0f172a);
scene.fog = new THREE.FogExp2(0x0f172a, 0.032);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.3;
container.appendChild(renderer.domElement);

// --- CONTRÔLES ORBITAUX FLUIDES ---
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.06;
controls.maxPolarAngle = Math.PI / 2 - 0.03;
controls.minDistance = 0.8;
controls.maxDistance = 14;

// --- ÉCLAIRAGE CLAIR & ARCHITECTURAL ---
const ambientLight = new THREE.AmbientLight(0xe2e8f0, 0.95);
scene.add(ambientLight);

const dirLight = new THREE.DirectionalLight(0xffffff, 1.65);
dirLight.position.set(4.5, 7.5, 5.5);
dirLight.castShadow = true;
dirLight.shadow.mapSize.set(2048, 2048);
dirLight.shadow.camera.near = 0.5;
dirLight.shadow.camera.far = 20;
scene.add(dirLight);

const fillLight = new THREE.DirectionalLight(0x93c5fd, 0.6);
fillLight.position.set(-4, 4, 3);
scene.add(fillLight);

// Spot plafonnier au-dessus de l'entrée
const porchSpot = new THREE.PointLight(0x38bdf8, 2.2, 7);
porchSpot.position.set(0, 2.65, 0.8);
scene.add(porchSpot);

// --- SOL & PARVIS ---
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(24, 24),
  new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.65, metalness: 0.15 })
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

const gridHelper = new THREE.GridHelper(24, 24, 0x475569, 0x1e293b);
gridHelper.position.y = 0.002;
scene.add(gridHelper);

// Tapis d'entrée
const matMesh = new THREE.Mesh(
  new THREE.BoxGeometry(1.4, 0.02, 0.85),
  new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.85 })
);
matMesh.position.set(0, 0.01, 0.7);
matMesh.receiveShadow = true;
scene.add(matMesh);

// --- FAÇADE & CADRE DE PORTE ---
const wallMat = new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.75 });
const metalMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.25, metalness: 0.8 });

const leftWall = new THREE.Mesh(new THREE.BoxGeometry(3.2, 3.2, 0.3), wallMat);
leftWall.position.set(-2.15, 1.6, 0);
leftWall.castShadow = true;
leftWall.receiveShadow = true;
scene.add(leftWall);

const rightWall = new THREE.Mesh(new THREE.BoxGeometry(3.2, 3.2, 0.3), wallMat);
rightWall.position.set(2.15, 1.6, 0);
rightWall.castShadow = true;
rightWall.receiveShadow = true;
scene.add(rightWall);

const topWall = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.9, 0.3), wallMat);
topWall.position.set(0, 2.75, 0);
topWall.castShadow = true;
scene.add(topWall);

const canopy = new THREE.Mesh(
  new THREE.BoxGeometry(2.2, 0.08, 1.1),
  new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.3, metalness: 0.6 })
);
canopy.position.set(0, 2.55, 0.45);
canopy.castShadow = true;
scene.add(canopy);

const frameLeft = new THREE.Mesh(new THREE.BoxGeometry(0.06, 2.3, 0.34), metalMat);
frameLeft.position.set(-0.52, 1.15, 0);
scene.add(frameLeft);

const frameRight = new THREE.Mesh(new THREE.BoxGeometry(0.06, 2.3, 0.34), metalMat);
frameRight.position.set(0.52, 1.15, 0);
scene.add(frameRight);

// --- PIVOT DE PORTE (CHARNIÈRE À GAUCHE) ---
const doorPivot = new THREE.Group();
doorPivot.position.set(-0.48, 0, 0);
scene.add(doorPivot);

const doorPanel = new THREE.Mesh(
  new THREE.BoxGeometry(0.96, 2.26, 0.08),
  new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.35, metalness: 0.2 })
);
doorPanel.position.set(0.48, 1.13, 0);
doorPanel.castShadow = true;
doorPanel.receiveShadow = true;
doorPivot.add(doorPanel);

const glassStrip = new THREE.Mesh(
  new THREE.BoxGeometry(0.16, 1.65, 0.09),
  new THREE.MeshPhysicalMaterial({
    color: 0xe0f2fe,
    roughness: 0.1,
    transmission: 0.65,
    transparent: true,
    opacity: 0.85,
  })
);
glassStrip.position.set(0.24, 1.2, 0);
doorPivot.add(glassStrip);

const handle = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.28, 0.14), metalMat);
handle.position.set(0.86, 1.05, 0.04);
doorPivot.add(handle);

// --- BOÎTIER SONNETTE CONNECTÉE ---
const bellGroup = new THREE.Group();
bellGroup.position.set(0.75, 1.38, 0.18);
scene.add(bellGroup);

const bellBody = new THREE.Mesh(
  new THREE.BoxGeometry(0.12, 0.24, 0.05),
  new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.25, metalness: 0.6 })
);
bellBody.castShadow = true;
bellGroup.add(bellBody);

const cameraLens = new THREE.Mesh(
  new THREE.CylinderGeometry(0.025, 0.025, 0.02, 24),
  new THREE.MeshStandardMaterial({ color: 0x020617, roughness: 0.05, metalness: 0.95 })
);
cameraLens.rotation.x = Math.PI / 2;
cameraLens.position.set(0, 0.06, 0.026);
bellGroup.add(cameraLens);

const pirDome = new THREE.Mesh(
  new THREE.SphereGeometry(0.018, 16, 16),
  new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.3 })
);
pirDome.position.set(0, 0.005, 0.025);
bellGroup.add(pirDome);

const ledRingMat = new THREE.MeshStandardMaterial({
  color: 0x38bdf8,
  emissive: 0x38bdf8,
  emissiveIntensity: 2.2,
});
const ledRing = new THREE.Mesh(new THREE.TorusGeometry(0.026, 0.005, 16, 32), ledRingMat);
ledRing.position.set(0, -0.065, 0.027);
bellGroup.add(ledRing);

// --- AVATAR VISITEUR 3D ---
const visitorGroup = new THREE.Group();
visitorGroup.position.set(0, 0, 3.2);
visitorGroup.visible = false;
scene.add(visitorGroup);

const torso = new THREE.Mesh(
  new THREE.CapsuleGeometry(0.22, 0.75, 8, 16),
  new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.45 })
);
torso.position.y = 0.85;
torso.castShadow = true;
visitorGroup.add(torso);

const head = new THREE.Mesh(
  new THREE.SphereGeometry(0.18, 20, 20),
  new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.35 })
);
head.position.y = 1.55;
head.castShadow = true;
visitorGroup.add(head);

// --- VARIABLES D'ANIMATION ---
let targetDoorAngle = 0;
let currentDoorAngle = 0;
let visitorPresent = false;
let targetVisitorZ = 3.2;
let alarmActive = false;
let cameraGoalPos = null;
let cameraGoalTarget = null;
let autoCloseTimer = null;

function getEntranceCameraPose() {
  const aspect = window.innerWidth / window.innerHeight;
  // Recul automatique si l'écran est étroit (ex: fenêtre partagée 50/50)
  const zoomFactor = aspect < 1.1 ? (1.1 / Math.max(aspect, 0.55)) : 1.0;
  return {
    pos: new THREE.Vector3(2.1 * zoomFactor, 1.85, 4.3 * zoomFactor),
    target: new THREE.Vector3(0, 1.15, 0),
  };
}

const initialPose = getEntranceCameraPose();
camera.position.copy(initialPose.pos);
controls.target.copy(initialPose.target);

function setLedState(mode) {
  if (mode === "OPEN") {
    ledRingMat.color.setHex(0x10b981);
    ledRingMat.emissive.setHex(0x10b981);
    porchSpot.color.setHex(0x10b981);
    hudLed.textContent = "ACCÈS AUTORISÉ (VERT)";
    hudLed.className = "val-green";
  } else if (mode === "ALARM") {
    ledRingMat.color.setHex(0xef4444);
    ledRingMat.emissive.setHex(0xef4444);
    porchSpot.color.setHex(0xef4444);
    hudLed.textContent = "ALERTE (ROUGE)";
    hudLed.className = "val-red";
  } else if (mode === "SCAN") {
    ledRingMat.color.setHex(0xfbbf24);
    ledRingMat.emissive.setHex(0xfbbf24);
    porchSpot.color.setHex(0xfbbf24);
    hudLed.textContent = "ANALYSE IA (ORANGE)";
    hudLed.className = "val-amber";
  } else {
    ledRingMat.color.setHex(0x38bdf8);
    ledRingMat.emissive.setHex(0x38bdf8);
    porchSpot.color.setHex(0x38bdf8);
    hudLed.textContent = "VEILLE (BLEU)";
    hudLed.className = "val-blue";
  }
}

function triggerApproachVisual() {
  visitorPresent = true;
  visitorGroup.visible = true;
  visitorGroup.position.z = 2.8;
  targetVisitorZ = 1.05;
  hudPir.textContent = "MOUVEMENT DÉTECTÉ";
  hudPir.className = "val-amber";
  setLedState("SCAN");
  hudLog.textContent = "Approche PIR : visiteur détecté devant la sonnette.";
}

function openDoorVisual() {
  alarmActive = false;
  targetDoorAngle = -Math.PI / 2.1;
  hudDoor.textContent = "OUVERTE (90°)";
  hudDoor.className = "val-green";
  setLedState("OPEN");
  hudLog.textContent = "Porte déverrouillée — Ouverture en cours.";

  if (autoCloseTimer) clearTimeout(autoCloseTimer);
  autoCloseTimer = setTimeout(() => {
    targetDoorAngle = 0;
    hudDoor.textContent = "FERMÉE (0°)";
    hudDoor.className = "val-neutral";
    setLedState("IDLE");
    visitorPresent = false;
    targetVisitorZ = 3.2;
    setTimeout(() => {
      if (!visitorPresent) visitorGroup.visible = false;
    }, 1200);
  }, 4000);
}

function triggerAlarmVisual() {
  targetDoorAngle = 0;
  alarmActive = true;
  hudDoor.textContent = "VERROUILLÉE + ALARME";
  hudDoor.className = "val-red";
  setLedState("ALARM");
  hudLog.textContent = "ALERTE : Accès refusé, alarme déclenchée !";

  if (autoCloseTimer) clearTimeout(autoCloseTimer);
  autoCloseTimer = setTimeout(() => {
    alarmActive = false;
    hudDoor.textContent = "FERMÉE (0°)";
    hudDoor.className = "val-neutral";
    setLedState("IDLE");
  }, 4000);
}

// --- CAMÉRAS & SIMULATION PIR ---
window.setCameraPreset = function (preset) {
  if (preset === "entrance") {
    const pose = getEntranceCameraPose();
    cameraGoalPos = pose.pos;
    cameraGoalTarget = pose.target;
  } else if (preset === "doorbell") {
    cameraGoalPos = new THREE.Vector3(1.1, 1.42, 0.9);
    cameraGoalTarget = new THREE.Vector3(0.75, 1.38, 0.18);
  } else if (preset === "top") {
    cameraGoalPos = new THREE.Vector3(0.1, 5.6, 3.6);
    cameraGoalTarget = new THREE.Vector3(0, 0.8, 0.4);
  }
};

window.simulateApproach = function () {
  triggerApproachVisual();
  if (client && client.connected) {
    client.publish(
      TOPIC_APPROACH,
      JSON.stringify({ event: "approach", source: "esp32_pir", status: 1 })
    );
  }
};

window.resetScene = function () {
  alarmActive = false;
  targetDoorAngle = 0;
  visitorPresent = false;
  visitorGroup.visible = false;
  hudDoor.textContent = "FERMÉE (0°)";
  hudDoor.className = "val-neutral";
  hudPir.textContent = "CALME";
  hudPir.className = "val-neutral";
  hudVisitor.textContent = "En attente";
  hudVisitor.className = "val-neutral";
  setLedState("IDLE");
  window.setCameraPreset("entrance");
  hudLog.textContent = "Scène 3D réinitialisée.";
};

// --- CONNEXION MQTT EMQX CLOUD ---
const client = mqtt.connect(BROKER_URL, MQTT_OPTIONS);

client.on("connect", () => {
  mqttBadge.textContent = "EMQX TLS : Connecté";
  mqttBadge.className = "status-pill connected";
  hudLog.textContent = "Jumeau 3D synchronisé avec EMQX Cloud (WSS 8084).";
  client.subscribe([TOPIC_APPROACH, TOPIC_RECOGNITION, TOPIC_CMD], { qos: 1 });
});

client.on("close", () => {
  mqttBadge.textContent = "EMQX TLS : Déconnecté";
  mqttBadge.className = "status-pill disconnected";
});

client.on("message", (topic, message) => {
  const raw = message.toString().trim();
  let data = null;
  try {
    data = JSON.parse(raw);
  } catch (e) {}

  if (topic === TOPIC_APPROACH) {
    triggerApproachVisual();
    return;
  }

  if (topic === TOPIC_RECOGNITION && data) {
    const name = data.visitor || "Inconnu";
    const ok = data.authorized === true;
    hudVisitor.textContent = ok ? `${name} (Autorisé)` : `${name} (Inconnu)`;
    hudVisitor.className = ok ? "val-green" : "val-amber";
    hudLog.textContent = ok
      ? `IA : ${name} reconnu — Accès autorisé.`
      : `IA : Visiteur inconnu — Décision sur Dashboard.`;
    return;
  }

  if (topic === TOPIC_CMD) {
    const action = data && data.action ? data.action : raw;
    if (action === "OPEN") openDoorVisual();
    if (action === "ALARM") triggerAlarmVisual();
  }
});

// --- BOUCLE DE RENDU ---
const clock = new THREE.Clock();

function animate() {
  requestAnimationFrame(animate);
  const elapsed = clock.getElapsedTime();

  currentDoorAngle += (targetDoorAngle - currentDoorAngle) * 0.08;
  doorPivot.rotation.y = currentDoorAngle;

  if (visitorGroup.visible) {
    visitorGroup.position.z += (targetVisitorZ - visitorGroup.position.z) * 0.05;
    visitorGroup.position.y = Math.abs(Math.sin(elapsed * 5)) * 0.025 * Math.abs(targetVisitorZ - visitorGroup.position.z);
  }

  if (alarmActive) {
    const pulse = Math.sin(elapsed * 14) > 0;
    porchSpot.intensity = pulse ? 3.8 : 0.4;
    ledRingMat.emissiveIntensity = pulse ? 4.2 : 0.4;
  } else {
    porchSpot.intensity = 2.2;
    ledRingMat.emissiveIntensity = 2.2 + Math.sin(elapsed * 3) * 0.4;
  }

  if (cameraGoalPos && cameraGoalTarget) {
    camera.position.lerp(cameraGoalPos, 0.08);
    controls.target.lerp(cameraGoalTarget, 0.08);
    if (camera.position.distanceTo(cameraGoalPos) < 0.03) {
      cameraGoalPos = null;
      cameraGoalTarget = null;
    }
  }

  controls.update();
  renderer.render(scene, camera);
}

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  const pose = getEntranceCameraPose();
  cameraGoalPos = pose.pos;
  cameraGoalTarget = pose.target;
});

animate();