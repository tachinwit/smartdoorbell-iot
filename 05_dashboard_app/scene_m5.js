// ==================================================
// CONTRIBUTION : MEMBRE 5 - INTEGRATION FINALE
// Visualisation 3D autonome pour le Dashboard
// ==================================================

import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js";

const canvas = document.getElementById("scene-m5");

if (canvas) {

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x172033);

    const camera = new THREE.PerspectiveCamera(
        60,
        canvas.clientWidth / canvas.clientHeight,
        0.1,
        100
    );

    camera.position.set(4, 3, 7);
    camera.lookAt(0, 1.5, 0);

    const renderer = new THREE.WebGLRenderer({
        canvas: canvas,
        antialias: true
    });

    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight);

    // Eclairage
    scene.add(new THREE.AmbientLight(0xffffff, 1.5));

    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(3, 6, 5);
    scene.add(light);

    // Sol
    const floor = new THREE.Mesh(
        new THREE.BoxGeometry(12, 0.2, 8),
        new THREE.MeshStandardMaterial({ color: 0x64748b })
    );

    floor.position.y = -0.1;
    scene.add(floor);

    // Encadrement
    const frameMaterial = new THREE.MeshStandardMaterial({
        color: 0x9ca3af
    });

    function createFrame(width, height, x, y) {
        const frame = new THREE.Mesh(
            new THREE.BoxGeometry(width, height, 0.3),
            frameMaterial
        );

        frame.position.set(x, y, 0);
        scene.add(frame);
    }

    createFrame(0.2, 4, -1.1, 2);
    createFrame(0.2, 4, 1.1, 2);
    createFrame(2.4, 0.2, 0, 4);

    // Representation visuelle de la porte
    const door = new THREE.Mesh(
        new THREE.BoxGeometry(2, 3.8, 0.15),
        new THREE.MeshStandardMaterial({
            color: 0x8b4513,
            roughness: 0.7
        })
    );

    door.position.set(0, 1.9, 0);
    scene.add(door);

    // Temoin lumineux visuel
    const indicator = new THREE.Mesh(
        new THREE.SphereGeometry(0.15, 24, 24),
        new THREE.MeshStandardMaterial({
            color: 0xff0000,
            emissive: 0xff0000
        })
    );

    indicator.position.set(0, 4.35, 0.2);
    scene.add(indicator);

    // Affichage
    function render() {
        renderer.render(scene, camera);
    }

    render();

    // Adaptation de la scene a la taille de la fenetre
    window.addEventListener("resize", () => {
        const width = canvas.clientWidth;
        const height = canvas.clientHeight;

        if (width === 0 || height === 0) return;

        camera.aspect = width / height;
        camera.updateProjectionMatrix();

        renderer.setSize(width, height);
        render();
    });
}

