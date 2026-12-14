import './style.css';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import {
  CSS2DRenderer,
  CSS2DObject,
} from 'three/examples/jsm/renderers/CSS2DRenderer.js';
import { ROOMS, FLOOR_LAYOUT } from './tourData.js';
import { STORAGE_BY_ROOM } from './storageData.js';

// --- DOM Elements ---
const container = document.getElementById('canvas-container');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingProgress = document.getElementById('loading-progress');
const modeSubtitle = document.getElementById('mode-subtitle');
const roomBadge = document.getElementById('room-badge');
const roomTitle = document.getElementById('room-title');
const roomBtns = document.querySelectorAll('.room-btn');

const btnModeTour = document.getElementById('btn-mode-tour');
const btnModeWalk = document.getElementById('btn-mode-walk');
const btnToggleCeiling = document.getElementById('btn-toggle-ceiling');
const btnToggleHotspots = document.getElementById('btn-toggle-hotspots');
const btnToggleStorageLabels = document.getElementById('btn-toggle-storage-labels');

const tourPanel = document.getElementById('tour-panel');
const tabWaypoints = document.getElementById('tab-waypoints');
const tabStorage = document.getElementById('tab-storage');
const paneWaypoints = document.getElementById('pane-waypoints');
const paneStorage = document.getElementById('pane-storage');

const waypointList = document.getElementById('waypoint-list');
const waypointCountLabel = document.getElementById('waypoint-count-label');
const btnAutoTour = document.getElementById('btn-auto-tour');
const storageSearch = document.getElementById('storage-search');
const storageList = document.getElementById('storage-list');

const infoCard = document.getElementById('info-card');
const infoTag = document.getElementById('info-tag');
const infoTitle = document.getElementById('info-title');
const infoDesc = document.getElementById('info-desc');
const btnCloseInfo = document.getElementById('btn-close-info');

const walkHud = document.getElementById('walk-hud');
const btnPrevStop = document.getElementById('btn-prev-stop');
const btnNextStop = document.getElementById('btn-next-stop');
const currentStopLabel = document.getElementById('current-stop-label');

// --- Scene, Camera, Renderers ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0f1520);

const camera = new THREE.PerspectiveCamera(
  58,
  window.innerWidth / window.innerHeight,
  0.05,
  100
);

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  powerPreference: 'high-performance',
});
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
container.appendChild(renderer.domElement);

const labelRenderer = new CSS2DRenderer();
labelRenderer.setSize(window.innerWidth, window.innerHeight);
labelRenderer.domElement.style.position = 'fixed';
labelRenderer.domElement.style.top = '0';
labelRenderer.domElement.style.left = '0';
labelRenderer.domElement.style.pointerEvents = 'none';
labelRenderer.domElement.style.zIndex = '10';
container.appendChild(labelRenderer.domElement);

// Environment & Lighting
const pmremGenerator = new THREE.PMREMGenerator(renderer);
scene.environment = pmremGenerator.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.65;

const hemiLight = new THREE.HemisphereLight(0xf1f5f9, 0x334155, 0.75);
scene.add(hemiLight);

const dirLight = new THREE.DirectionalLight(0xfffbeb, 1.35);
dirLight.position.set(4.5, 6.0, 3.5);
dirLight.castShadow = true;
dirLight.shadow.mapSize.set(1024, 1024);
dirLight.shadow.camera.near = 0.5;
dirLight.shadow.camera.far = 20;
dirLight.shadow.camera.left = -5;
dirLight.shadow.camera.right = 5;
dirLight.shadow.camera.top = 5;
dirLight.shadow.camera.bottom = -5;
dirLight.shadow.bias = -0.0005;
scene.add(dirLight);

const ceilingLights = [];

function rebuildCeilingLights(coords) {
  ceilingLights.forEach((l) => scene.remove(l));
  ceilingLights.length = 0;
  coords.forEach(([x, y, z]) => {
    const pt = new THREE.PointLight(0xf8fafc, 1.8, 9, 1.4);
    pt.position.set(x, y, z);
    scene.add(pt);
    ceilingLights.push(pt);
  });
}

// --- Orbit Controls (Tour Mode) ---
const orbitControls = new OrbitControls(camera, renderer.domElement);
orbitControls.enableDamping = true;
orbitControls.dampingFactor = 0.07;
orbitControls.minDistance = 0.4;
orbitControls.maxDistance = 12;
orbitControls.maxPolarAngle = Math.PI * 0.88;

// --- State ---
let currentRoomId = 'C401';
let WAYPOINTS = ROOMS.C401.waypoints;
let HOTSPOTS = ROOMS.C401.hotspots;
let WALK_BOUNDS = ROOMS.C401.walkBounds;
let STORAGE_UNITS = STORAGE_BY_ROOM.C401;
let currentModelRoot = null;

let mode = 'tour'; // 'tour' | 'walk'
let ceilingVisible = false;
let hotspotsVisible = true;
let storageLabelsVisible = false;
let currentWaypointIndex = 0;
let autoTourTimer = null;
let selectedStorageId = null;

const ceilingMeshes = [];
const hotspotObjects = [];
const storageMeshMap = new Map(); // meshName -> { unit, mesh, center, badge, badgeEl, origMaterial }
const storagePickables = [];

const highlightMaterial = new THREE.MeshStandardMaterial({
  color: 0xf59e0b,
  emissive: 0xd97706,
  emissiveIntensity: 0.65,
  roughness: 0.35,
  metalness: 0.15,
});

// Camera fly animation state
let flyAnim = null;

// First-person walkthrough state
const walkState = {
  yaw: 0,
  pitch: 0,
  keys: new Set(),
  dpad: { forward: false, backward: false, left: false, right: false },
  dragging: false,
  lastX: 0,
  lastY: 0,
};

// Raycaster for clicking storage units in 3D
const raycaster = new THREE.Raycaster();
const pointerNDC = new THREE.Vector2();
let pointerDownPos = { x: 0, y: 0 };

// --- Load GLB Model per Room ---
const loader = new GLTFLoader();

function clearCurrentRoom() {
  stopAutoTour();
  clearStorageHighlight();
  if (currentModelRoot) {
    scene.remove(currentModelRoot);
    currentModelRoot = null;
  }
  ceilingMeshes.length = 0;
  hotspotObjects.forEach((h) => scene.remove(h));
  hotspotObjects.length = 0;
  storageMeshMap.forEach((entry) => scene.remove(entry.badge));
  storageMeshMap.clear();
  storagePickables.length = 0;
}

function buildCombinedConnectors(group) {
  const floorMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.7 });
  const wallMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.85 });
  const stairMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.6 });

  FLOOR_LAYOUT.corridors.forEach((c) => {
    const floor = new THREE.Mesh(new THREE.BoxGeometry(c.w, 0.08, c.d), floorMat);
    floor.position.set(c.x + c.w / 2, -0.04, c.z + c.d / 2);
    floor.receiveShadow = true;
    group.add(floor);
  });

  const sw = FLOOR_LAYOUT.stairwell;
  const swBase = new THREE.Mesh(new THREE.BoxGeometry(sw.w, 0.08, sw.d), wallMat);
  swBase.position.set(sw.x + sw.w / 2, -0.04, sw.z + sw.d / 2);
  group.add(swBase);

  // Stair steps visual
  for (let i = 0; i < 10; i++) {
    const step = new THREE.Mesh(new THREE.BoxGeometry(sw.w * 0.42, 0.16, 0.34), stairMat);
    step.position.set(sw.x + sw.w * 0.28, 0.08 + i * 0.16, sw.z + 1.8 + i * 0.36);
    group.add(step);
  }
}

function loadCombinedFloor() {
  const group = new THREE.Group();
  currentModelRoot = group;
  scene.add(group);
  buildCombinedConnectors(group);

  let remaining = FLOOR_LAYOUT.rooms.length;
  FLOOR_LAYOUT.rooms.forEach((rCfg) => {
    const roomUrl = ROOMS[rCfg.id].modelUrl;
    loader.load(
      roomUrl,
      (gltf) => {
        const sub = gltf.scene;
        sub.position.set(...rCfg.position);
        sub.rotation.y = rCfg.rotationY;
        sub.traverse((obj) => {
          if (!obj.isMesh) return;
          const name = obj.name || '';
          if (
            name.startsWith('CeilGrid') ||
            name.startsWith('Ceiling_') ||
            name.startsWith('Corridor_Ceiling')
          ) {
            ceilingMeshes.push(obj);
          }
        });
        group.add(sub);
        remaining -= 1;
        loadingProgress.textContent = `${Math.round(((3 - remaining) / 3) * 100)}%`;
        if (remaining === 0) {
          initHotspots();
          setHotspotsVisibility(hotspotsVisible);
          renderStorageList('');
          goToWaypoint(0, true);
          loadingOverlay.classList.add('fade-out');
          setTimeout(() => {
            loadingOverlay.style.display = 'none';
          }, 450);
        }
      },
      undefined,
      (err) => console.error(`Failed to load ${roomUrl}:`, err)
    );
  });
}

function loadRoom(roomId) {
  const cfg = ROOMS[roomId];
  if (!cfg) return;
  currentRoomId = roomId;
  WAYPOINTS = cfg.waypoints;
  HOTSPOTS = cfg.hotspots;
  WALK_BOUNDS = cfg.walkBounds;
  STORAGE_UNITS = STORAGE_BY_ROOM[roomId] || [];

  roomBadge.textContent = cfg.id;
  roomTitle.textContent = `${cfg.name} 3D 导览`;
  roomBtns.forEach((b) => b.classList.toggle('active', b.dataset.room === roomId));

  clearCurrentRoom();
  rebuildCeilingLights(cfg.ceilingLights);
  if (mode === 'walk') setMode('tour');

  loadingOverlay.style.display = 'flex';
  loadingOverlay.classList.remove('fade-out');
  loadingProgress.textContent = '0%';

  if (cfg.isCombined) {
    loadCombinedFloor();
    return;
  }

  loader.load(
    cfg.modelUrl,
    (gltf) => {
      const root = gltf.scene;
      currentModelRoot = root;
      const unitByMesh = new Map(STORAGE_UNITS.map((u) => [u.meshName, u]));

      root.traverse((obj) => {
        if (!obj.isMesh) return;
        const name = obj.name || '';
        const isGlass =
          name.includes('Glass') ||
          name.includes('SkyBackdrop') ||
          (obj.material && obj.material.transparent);

        if (!isGlass) {
          obj.castShadow = true;
          obj.receiveShadow = true;
        }

        if (
          name.startsWith('CeilGrid') ||
          name.startsWith('Ceiling_') ||
          name.startsWith('Corridor_Ceiling')
        ) {
          ceilingMeshes.push(obj);
        }

        const unit = unitByMesh.get(name);
        if (unit) {
          obj.userData.storageId = unit.id;
          storagePickables.push(obj);

          const box = new THREE.Box3().setFromObject(obj);
          const center = box.getCenter(new THREE.Vector3());

          const badgeEl = document.createElement('button');
          badgeEl.className = 'storage-badge-3d';
          badgeEl.textContent = unit.id;
          badgeEl.addEventListener('click', (e) => {
            e.stopPropagation();
            selectStorageUnit(unit.id);
          });

          const badge = new CSS2DObject(badgeEl);
          badge.position.copy(center);
          badge.visible = storageLabelsVisible;
          scene.add(badge);

          storageMeshMap.set(unit.id, {
            unit,
            mesh: obj,
            center,
            badge,
            badgeEl,
            origMaterial: obj.material,
          });
        }
      });

      scene.add(root);
      initHotspots();
      setHotspotsVisibility(hotspotsVisible);
      renderStorageList(storageSearch.value);
      goToWaypoint(0, true);

      loadingOverlay.classList.add('fade-out');
      setTimeout(() => {
        loadingOverlay.style.display = 'none';
      }, 450);
    },
    (xhr) => {
      if (xhr.total > 0) {
        const pct = Math.min(100, Math.round((xhr.loaded / xhr.total) * 100));
        loadingProgress.textContent = `${pct}%`;
      }
    },
    (err) => {
      console.error(`Failed to load ${cfg.modelUrl}:`, err);
      loadingProgress.textContent = '模型加载失败，请检查控制台';
    }
  );
}

roomBtns.forEach((btn) => {
  btn.addEventListener('click', () => {
    if (btn.dataset.room !== currentRoomId) {
      loadRoom(btn.dataset.room);
    }
  });
});

loadRoom('C401');

// --- Ceiling Visibility ---
function setCeilingVisibility(visible) {
  ceilingVisible = visible;
  ceilingMeshes.forEach((m) => {
    m.visible = visible;
  });
  btnToggleCeiling.textContent = visible ? '隐藏吊顶' : '显示吊顶';
  btnToggleCeiling.classList.toggle('active', !visible);
}

// --- Storage Selection & Highlight ---
function updateStorageBadges() {
  storageMeshMap.forEach((entry, id) => {
    const isSelected = id === selectedStorageId;
    entry.badge.visible = storageLabelsVisible || isSelected;
    entry.badgeEl.classList.toggle('selected', isSelected);
  });
}

function clearStorageHighlight() {
  if (!selectedStorageId) return;
  const prev = storageMeshMap.get(selectedStorageId);
  if (prev) {
    prev.mesh.material = prev.origMaterial;
  }
  selectedStorageId = null;
  updateStorageBadges();
  renderStorageList(storageSearch.value);
}

function selectStorageUnit(id) {
  stopAutoTour();
  const entry = storageMeshMap.get(id);
  if (!entry) return;

  if (selectedStorageId && selectedStorageId !== id) {
    const prev = storageMeshMap.get(selectedStorageId);
    if (prev) prev.mesh.material = prev.origMaterial;
  }

  selectedStorageId = id;
  entry.mesh.material = highlightMaterial;
  updateStorageBadges();
  renderStorageList(storageSearch.value);

  const { unit, center } = entry;
  showInfoCard(
    `${unit.zone} · ${unit.type}`,
    `储物编号：${unit.id}`,
    `存放物品：${unit.items.join('、')}`
  );

  if (mode === 'tour') {
    const offset = new THREE.Vector3(...unit.viewOffset);
    const camPos = center.clone().add(offset);
    startFlyAnimation(camPos, center);
  }
}

function renderStorageList(query = '') {
  const q = query.trim().toLowerCase();
  storageList.innerHTML = '';

  const filtered = STORAGE_UNITS.filter((u) => {
    if (!q) return true;
    return (
      u.id.toLowerCase().includes(q) ||
      u.zone.toLowerCase().includes(q) ||
      u.type.toLowerCase().includes(q) ||
      u.items.some((it) => it.toLowerCase().includes(q))
    );
  });

  if (filtered.length === 0) {
    storageList.innerHTML =
      '<li class="storage-item"><div class="storage-type">未找到匹配的储物编号或物品</div></li>';
    return;
  }

  filtered.forEach((u) => {
    const li = document.createElement('li');
    li.className = `storage-item ${u.id === selectedStorageId ? 'active' : ''}`;
    li.innerHTML = `
      <div class="storage-item-top">
        <span class="storage-code">${u.id}</span>
        <span class="storage-type">${u.zone} · ${u.type}</span>
      </div>
      <div class="storage-items-preview">${u.items.join(' / ')}</div>
    `;
    li.addEventListener('click', () => {
      if (mode !== 'tour') setMode('tour');
      selectStorageUnit(u.id);
    });
    storageList.appendChild(li);
  });
}

storageSearch.addEventListener('input', (e) => {
  renderStorageList(e.target.value);
});

btnToggleStorageLabels.addEventListener('click', () => {
  storageLabelsVisible = !storageLabelsVisible;
  btnToggleStorageLabels.classList.toggle('active', storageLabelsVisible);
  updateStorageBadges();
});

// Panel tabs
tabWaypoints.addEventListener('click', () => {
  tabWaypoints.classList.add('active');
  tabStorage.classList.remove('active');
  paneWaypoints.classList.remove('hidden');
  paneStorage.classList.add('hidden');
});

tabStorage.addEventListener('click', () => {
  tabStorage.classList.add('active');
  tabWaypoints.classList.remove('active');
  paneStorage.classList.remove('hidden');
  paneWaypoints.classList.add('hidden');
});

// --- Hotspots ---
function initHotspots() {
  HOTSPOTS.forEach((hs) => {
    const el = document.createElement('button');
    el.className = 'hotspot-marker';
    el.innerHTML = `<span class="hotspot-dot"></span><span>${hs.label}</span>`;
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      if (hs.jumpRoom) {
        loadRoom(hs.jumpRoom);
        return;
      }
      clearStorageHighlight();
      showInfoCard(hs.tag, hs.label, hs.description);
      if (mode === 'tour') {
        const target = new THREE.Vector3(...hs.position);
        const offset = camera.position.clone().sub(orbitControls.target);
        if (offset.length() > 2.6) offset.setLength(2.2);
        const nextPos = target.clone().add(offset);
        if (nextPos.y < 1.1) nextPos.y = 1.45;
        startFlyAnimation(nextPos, target);
      }
    });

    const label = new CSS2DObject(el);
    label.position.set(...hs.position);
    scene.add(label);
    hotspotObjects.push(label);
  });
}

function setHotspotsVisibility(visible) {
  hotspotsVisible = visible;
  hotspotObjects.forEach((obj) => {
    obj.visible = visible;
  });
  btnToggleHotspots.classList.toggle('active', visible);
}

// --- Info Card ---
function showInfoCard(tag, title, desc) {
  infoTag.textContent = tag;
  infoTitle.textContent = title;
  infoDesc.textContent = desc;
  infoCard.classList.remove('hidden');
}

btnCloseInfo.addEventListener('click', () => {
  infoCard.classList.add('hidden');
  clearStorageHighlight();
});

// --- Waypoint UI & Camera Flight ---
function renderWaypointList() {
  if (waypointCountLabel) {
    waypointCountLabel.textContent = `预设视角 (${WAYPOINTS.length})`;
  }
  waypointList.innerHTML = '';
  WAYPOINTS.forEach((wp, idx) => {
    const li = document.createElement('li');
    li.className = `waypoint-item ${idx === currentWaypointIndex ? 'active' : ''}`;
    li.innerHTML = `<span class="wp-index">${idx + 1}</span><span>${wp.name}</span>`;
    li.addEventListener('click', () => {
      stopAutoTour();
      clearStorageHighlight();
      if (mode !== 'tour') setMode('tour');
      goToWaypoint(idx);
    });
    waypointList.appendChild(li);
  });
}

function startFlyAnimation(toPos, toTarget, durationMs = 850) {
  flyAnim = {
    startPos: camera.position.clone(),
    startTarget: orbitControls.target.clone(),
    endPos: toPos.clone(),
    endTarget: toTarget.clone(),
    startTime: performance.now(),
    duration: durationMs,
  };
}

function goToWaypoint(index, instant = false) {
  currentWaypointIndex = (index + WAYPOINTS.length) % WAYPOINTS.length;
  const wp = WAYPOINTS[currentWaypointIndex];

  setCeilingVisibility(!wp.hideCeiling);
  currentStopLabel.textContent = `${currentWaypointIndex + 1} / ${WAYPOINTS.length} · ${wp.name}`;
  renderWaypointList();
  showInfoCard(wp.tag, wp.name, wp.description);

  const nextPos = new THREE.Vector3(...wp.position);
  const nextTarget = new THREE.Vector3(...wp.target);

  if (instant) {
    camera.position.copy(nextPos);
    orbitControls.target.copy(nextTarget);
    orbitControls.update();
    flyAnim = null;
  } else {
    startFlyAnimation(nextPos, nextTarget);
  }
}

// --- Auto Tour ---
function stopAutoTour() {
  if (autoTourTimer) {
    clearInterval(autoTourTimer);
    autoTourTimer = null;
    btnAutoTour.classList.remove('active');
    btnAutoTour.textContent = '自动巡游';
  }
}

btnAutoTour.addEventListener('click', () => {
  if (autoTourTimer) {
    stopAutoTour();
  } else {
    clearStorageHighlight();
    if (mode !== 'tour') setMode('tour');
    btnAutoTour.classList.add('active');
    btnAutoTour.textContent = '停止巡游';
    autoTourTimer = setInterval(() => {
      goToWaypoint(currentWaypointIndex + 1);
    }, 4500);
  }
});

// --- Mode Switching ---
function clampWalkPosition(pos) {
  const { room, corridor, eyeHeight } = WALK_BOUNDS;
  pos.y = eyeHeight;

  const inCorridorZ = pos.z >= corridor.minZ;
  if (inCorridorZ) {
    pos.x = THREE.MathUtils.clamp(pos.x, corridor.minX, corridor.maxX);
    pos.z = THREE.MathUtils.clamp(pos.z, corridor.minZ, corridor.maxZ);
  } else {
    pos.x = THREE.MathUtils.clamp(pos.x, room.minX, room.maxX);
    pos.z = THREE.MathUtils.clamp(pos.z, room.minZ, room.maxZ);
  }
  return pos;
}

function setMode(nextMode) {
  if (mode === nextMode) return;
  mode = nextMode;
  flyAnim = null;

  if (mode === 'walk') {
    stopAutoTour();
    orbitControls.enabled = false;
    setCeilingVisibility(true);

    const startPos = camera.position.clone();
    const { room, corridor, entry } = WALK_BOUNDS;
    if (
      startPos.y > 2.4 ||
      startPos.x < room.minX ||
      startPos.x > room.maxX ||
      startPos.z > corridor.maxZ ||
      startPos.z < room.minZ
    ) {
      startPos.set(...entry);
      walkState.yaw = 0;
      walkState.pitch = -0.05;
    } else {
      clampWalkPosition(startPos);
      const euler = new THREE.Euler().setFromQuaternion(camera.quaternion, 'YXZ');
      walkState.yaw = euler.y;
      walkState.pitch = THREE.MathUtils.clamp(
        euler.x,
        -Math.PI / 3,
        Math.PI / 3
      );
    }
    camera.position.copy(startPos);
    camera.rotation.order = 'YXZ';
    camera.rotation.set(walkState.pitch, walkState.yaw, 0);

    btnModeWalk.classList.add('active');
    btnModeTour.classList.remove('active');
    walkHud.classList.remove('hidden');
    tourPanel.classList.add('hidden');
    infoCard.classList.add('hidden');
    modeSubtitle.textContent = '第一人称漫游 · WASD 移动 / 鼠标拖拽环顾 / 点击柜门查编号';
  } else {
    orbitControls.enabled = true;
    btnModeTour.classList.add('active');
    btnModeWalk.classList.remove('active');
    walkHud.classList.add('hidden');
    tourPanel.classList.remove('hidden');
    modeSubtitle.textContent = '定点导览模式 · 拖拽旋转 / 滚轮缩放 / 点击抽屉柜门查编号';
    goToWaypoint(currentWaypointIndex);
  }
}

btnModeTour.addEventListener('click', () => setMode('tour'));
btnModeWalk.addEventListener('click', () => setMode('walk'));

btnToggleCeiling.addEventListener('click', () => {
  setCeilingVisibility(!ceilingVisible);
});

btnToggleHotspots.addEventListener('click', () => {
  setHotspotsVisibility(!hotspotsVisible);
});

btnPrevStop.addEventListener('click', () => {
  stopAutoTour();
  clearStorageHighlight();
  if (mode !== 'tour') setMode('tour');
  goToWaypoint(currentWaypointIndex - 1);
});

btnNextStop.addEventListener('click', () => {
  stopAutoTour();
  clearStorageHighlight();
  if (mode !== 'tour') setMode('tour');
  goToWaypoint(currentWaypointIndex + 1);
});

// --- Pointer / Click / First-Person Input Handlers ---
window.addEventListener('keydown', (e) => {
  if (document.activeElement === storageSearch) return;
  walkState.keys.add(e.code);
});
window.addEventListener('keyup', (e) => {
  walkState.keys.delete(e.code);
});

renderer.domElement.addEventListener('pointerdown', (e) => {
  pointerDownPos = { x: e.clientX, y: e.clientY };
  if (mode === 'tour') {
    stopAutoTour();
    flyAnim = null;
    return;
  }
  walkState.dragging = true;
  walkState.lastX = e.clientX;
  walkState.lastY = e.clientY;
});

window.addEventListener('pointermove', (e) => {
  if (mode !== 'walk' || !walkState.dragging) return;
  const dx = e.clientX - walkState.lastX;
  const dy = e.clientY - walkState.lastY;
  walkState.lastX = e.clientX;
  walkState.lastY = e.clientY;

  const sensitivity = 0.0032;
  walkState.yaw -= dx * sensitivity;
  walkState.pitch = THREE.MathUtils.clamp(
    walkState.pitch - dy * sensitivity,
    -Math.PI / 2.4,
    Math.PI / 2.4
  );
  camera.rotation.order = 'YXZ';
  camera.rotation.set(walkState.pitch, walkState.yaw, 0);
});

window.addEventListener('pointerup', (e) => {
  walkState.dragging = false;

  // Treat short pointer tap as click to pick storage unit
  const dist = Math.hypot(
    e.clientX - pointerDownPos.x,
    e.clientY - pointerDownPos.y
  );
  if (dist < 5 && e.target === renderer.domElement) {
    const rect = renderer.domElement.getBoundingClientRect();
    pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(pointerNDC, camera);
    const hits = raycaster.intersectObjects(storagePickables, false);
    if (hits.length > 0) {
      const storageId = hits[0].object.userData.storageId;
      if (storageId) selectStorageUnit(storageId);
    }
  }
});

// On-screen D-pad
document.querySelectorAll('.dpad-btn').forEach((btn) => {
  const dir = btn.dataset.dir;
  const setFlag = (val) => {
    walkState.dpad[dir] = val;
  };
  btn.addEventListener('pointerdown', (e) => {
    e.preventDefault();
    setFlag(true);
  });
  btn.addEventListener('pointerup', () => setFlag(false));
  btn.addEventListener('pointerleave', () => setFlag(false));
});

// --- Resize ---
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  labelRenderer.setSize(window.innerWidth, window.innerHeight);
});

// --- Render Loop ---
const clock = new THREE.Clock();
const forwardVec = new THREE.Vector3();
const rightVec = new THREE.Vector3();

function updateWalk(dt) {
  const moveForward =
    (walkState.keys.has('KeyW') ||
      walkState.keys.has('ArrowUp') ||
      walkState.dpad.forward
      ? 1
      : 0) -
    (walkState.keys.has('KeyS') ||
      walkState.keys.has('ArrowDown') ||
      walkState.dpad.backward
      ? 1
      : 0);

  const moveRight =
    (walkState.keys.has('KeyD') ||
      walkState.keys.has('ArrowRight') ||
      walkState.dpad.right
      ? 1
      : 0) -
    (walkState.keys.has('KeyA') ||
      walkState.keys.has('ArrowLeft') ||
      walkState.dpad.left
      ? 1
      : 0);

  if (moveForward === 0 && moveRight === 0) return;

  const speed =
    walkState.keys.has('ShiftLeft') || walkState.keys.has('ShiftRight')
      ? 2.4
      : 1.4;

  forwardVec.set(-Math.sin(walkState.yaw), 0, -Math.cos(walkState.yaw)).normalize();
  rightVec.set(Math.cos(walkState.yaw), 0, -Math.sin(walkState.yaw)).normalize();

  const deltaPos = new THREE.Vector3()
    .addScaledVector(forwardVec, moveForward)
    .addScaledVector(rightVec, moveRight);

  if (deltaPos.lengthSq() > 0) {
    deltaPos.normalize().multiplyScalar(speed * dt);
    camera.position.add(deltaPos);
    clampWalkPosition(camera.position);
  }
}

function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.1);

  if (mode === 'tour') {
    if (flyAnim) {
      const elapsed = performance.now() - flyAnim.startTime;
      const t = Math.min(1, elapsed / flyAnim.duration);
      const k = easeInOutCubic(t);
      camera.position.lerpVectors(flyAnim.startPos, flyAnim.endPos, k);
      orbitControls.target.lerpVectors(flyAnim.startTarget, flyAnim.endTarget, k);
      if (t >= 1) flyAnim = null;
    }
    orbitControls.update();
  } else {
    updateWalk(dt);
  }

  renderer.render(scene, camera);
  labelRenderer.render(scene, camera);
}

renderWaypointList();
animate();
