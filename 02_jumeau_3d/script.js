import * as THREE from "three";


// 1. CREATION DE LA SCENE

const scene = new THREE.Scene();

scene.background = new THREE.Color(0x172033);


// 2. CAMERA

const canvas = document.getElementById("scene");

const camera = new THREE.PerspectiveCamera(
    60,
    canvas.clientWidth / canvas.clientHeight,
    0.1,
    1000
);

camera.position.set(4, 3, 7); //définit où se trouve la caméra

camera.lookAt(0, 1.8, 0); //définit la direction de son regard

// 3. RENDERER

const renderer = new THREE.WebGLRenderer({
    canvas: canvas,
    antialias: true
});

renderer.setSize(
    canvas.clientWidth,
    canvas.clientHeight
);

renderer.setPixelRatio(
    Math.min(window.devicePixelRatio, 2)
);

renderer.shadowMap.enabled = true;


// 4. ECLAIRAGE

const ambientLight = new THREE.AmbientLight(
    0xffffff,
    1.5
);

scene.add(ambientLight);

const directionalLight = new THREE.DirectionalLight(
    0xffffff,
    2
);

directionalLight.position.set(3, 6, 5);

directionalLight.castShadow = true;

scene.add(directionalLight);


// 5. CRÉATION DU SOL

const floor = new THREE.Mesh(
    new THREE.BoxGeometry(12, 0.2, 8),

    new THREE.MeshStandardMaterial({
        color: 0x64748b
    })
);

floor.position.y = -0.1;

floor.receiveShadow = true;

scene.add(floor);


// 6. ENCADREMENT DE LA PORTE

const frameMaterial = new THREE.MeshStandardMaterial({
    color: 0x9ca3af
});

function createFrame(width, height, x, y) {

    const geometry = new THREE.BoxGeometry(
        width,
        height,
        0.3
    );

    const frame = new THREE.Mesh(
        geometry,
        frameMaterial
    );

    frame.position.set(x, y, 0);

    frame.castShadow = true;

    scene.add(frame);
}

// Cote gauche
createFrame(0.2, 4, -1.1, 2);

// Cote droit
createFrame(0.2, 4, 1.1, 2);

// Partie superieure
createFrame(2.4, 0.2, 0, 4);


// ======================================
// 7. PORTE PIVOTANTE
// ======================================

const doorPivot = new THREE.Group();

// Position de la charniere
doorPivot.position.set(-1, 0, 0.15);

scene.add(doorPivot);

// Creation du panneau
const door = new THREE.Mesh(
    new THREE.BoxGeometry(2, 3.8, 0.15),

    new THREE.MeshStandardMaterial({
        color: 0x8b4513,
        roughness: 0.7
    })
);

// Position du panneau par rapport a la charniere
door.position.set(1, 1.9, 0);

door.castShadow = true;

doorPivot.add(door);


// ======================================
// 8. POIGNEE
// ======================================

const handle = new THREE.Mesh(
    new THREE.SphereGeometry(0.09, 20, 20),

    new THREE.MeshStandardMaterial({
        color: 0xffd700,
        metalness: 0.8
    })
);

handle.position.set(1.75, 1.9, 0.12);

doorPivot.add(handle);


// ======================================
// 9. TEMOIN LUMINEUX
// ======================================

const indicatorMaterial = new THREE.MeshStandardMaterial({
    color: 0xff0000,
    emissive: 0xff0000,
    emissiveIntensity: 1
});

const indicator = new THREE.Mesh(
    new THREE.SphereGeometry(0.15, 24, 24),
    indicatorMaterial
);

indicator.position.set(0, 4.35, 0.2);

scene.add(indicator);


// ======================================
// 10. CONTROLE DE LA PORTE
// ======================================

let targetRotation = 0;

function openDoor() {

    targetRotation = -Math.PI / 2;

    document.getElementById("doorStatus").textContent =
        "Porte ouverte";

    indicatorMaterial.color.set(0x00ff00);

    indicatorMaterial.emissive.set(0x00ff00);

    document.getElementById("indicator").style.background =
        "#00ff00";
}


function closeDoor() {

    targetRotation = 0;

    document.getElementById("doorStatus").textContent =
        "Porte fermée";

    indicatorMaterial.color.set(0xff0000);

    indicatorMaterial.emissive.set(0xff0000);

    document.getElementById("indicator").style.background =
        "#ff0000";
}


// Connexion des boutons

document.getElementById("openBtn").addEventListener(
    "click",
    openDoor
);

document.getElementById("closeBtn").addEventListener(
    "click",
    closeDoor
);


// ======================================
// 11. ANIMATION
// ======================================

function animate() {

    requestAnimationFrame(animate);

    doorPivot.rotation.y +=
        (targetRotation - doorPivot.rotation.y) * 0.05;

    renderer.render(scene, camera);
}

animate();


// ======================================
// 12. CONNEXION MQTT WEBSOCKETS
// ======================================

const brokerURL = "ws://broker.hivemq.com:8000/mqtt";

const client = mqtt.connect(brokerURL);

client.on("connect", function () {

    console.log("MQTT Connected!");

    document.getElementById("connection").textContent =
        "MQTT : Connecté";

    // Topics provisoires a confirmer avec l'equipe

    client.subscribe("approach");

    client.subscribe("cmd");

});


client.on("message", function (topic, message) {

    const data = message.toString().trim();

    console.log("Topic:", topic);

    console.log("Message:", data);

    if (topic === "cmd") {

        if (data.toUpperCase() === "OPEN") {

            openDoor();

        }

        else if (data.toUpperCase() === "CLOSE") {

            closeDoor();

        }

    }

    if (topic === "approach") {

        console.log("Presence detectee:", data);

    }

});


client.on("error", function (error) {

    console.error("MQTT Error:", error);

    document.getElementById("connection").textContent =
        "MQTT : Erreur de connexion";

});


// ======================================
// 13. RESPONSIVE
// ======================================

window.addEventListener("resize", function () {

    const width = canvas.clientWidth;

    const height = canvas.clientHeight;

    camera.aspect = width / height;

    camera.updateProjectionMatrix();

    renderer.setSize(width, height);

});