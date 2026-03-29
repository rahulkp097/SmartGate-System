// --- Elements ---
const statusLabel = document.getElementById('status-label');
const gateIcon = document.getElementById('gate-icon');
const historyBody = document.getElementById('history-body');
const vehiclesBody = document.getElementById('vehicles-body');
const modalOverlay = document.getElementById('modal-overlay');
const modalBox = document.getElementById('modal-box');
const modalTitle = document.getElementById('modal-title');
const modalMessage = document.getElementById('modal-message');
const modalConfirmBtn = document.getElementById('modal-confirm');
const modalCancelBtn = document.getElementById('modal-cancel');

const btnStartIn = document.getElementById('btn-start-in');
const btnStartOut = document.getElementById('btn-start-out');
const btnStopCamera = document.getElementById('btn-stop-camera');
const cameraStatusLabel = document.getElementById('camera-status');

let currentModalCallback = null;
const btnOpen = document.getElementById('btn-open');
const btnClose = document.getElementById('btn-close');
const addVehicleForm = document.getElementById('add-vehicle-form');
const navLinks = document.querySelectorAll('.nav-links li');
const tabPanes = document.querySelectorAll('.tab-pane');
const pageTitle = document.getElementById('page-title');
const pageSubtitle = document.getElementById('page-subtitle');

let currentTab = 'dashboard';

// --- Tab Switching
document.querySelectorAll('.nav-links li').forEach(link => {
    link.onclick = () => {
        document.querySelectorAll('.nav-links li').forEach(l => l.classList.remove('active'));
        document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
        
        link.classList.add('active');
        const tabId = link.getAttribute('data-tab');
        document.getElementById(`tab-${tabId}`).classList.add('active');
        
        // Update Title
        const titles = {
            'dashboard': ['Dashboard', 'Real-time access control & monitoring'],
            'management': ['Vehicle Management', 'Authorize and manage vehicle access']
        };
        document.getElementById('page-title').textContent = titles[tabId][0];
        document.getElementById('page-subtitle').textContent = titles[tabId][1];

        // Refresh data when switching
        if (tabId === 'dashboard') {
            updateStatus();
            updateCameraStatus();
        }
        if (tabId === 'management') fetchVehicles();
    };
});

function updateHeaderText(tab) {
    if (tab === 'dashboard') {
        pageTitle.textContent = 'Dashboard';
        pageSubtitle.textContent = 'Real-time access control & monitoring';
    } else {
        pageTitle.textContent = 'Vehicle Management';
        pageSubtitle.textContent = 'Authorize and manage vehicle access';
    }
}

// --- Dashboard Logic ---
async function updateStatus() {
    if (currentTab !== 'dashboard') return;
    try {
        const response = await fetch('/api/status');
        const data = await response.json();
        
        statusLabel.textContent = data.state;
        statusLabel.className = `badge ${data.state}`;
        
        if (data.state === 'open') {
            gateIcon.classList.add('gate-open');
        } else {
            gateIcon.classList.remove('gate-open');
        }

        renderHistory(data.recent_logs);
    } catch (error) {
        console.error('Status Error:', error);
    }
}

function renderHistory(logs) {
    if (!logs) return;
    historyBody.innerHTML = logs.map(log => `
        <tr>
            <td>${log.datetime}</td>
            <td><strong>${log.plate}</strong></td>
            <td>
                <span class="direction-tag ${log.direction.toLowerCase()}">
                    ${log.direction}
                </span>
            </td>
            <td>
                <span class="status-tag ${log.authorized ? 'authorized' : 'denied'}">
                    ${log.authorized ? 'AUTHORIZED' : 'DENIED'}
                </span>
            </td>
        </tr>
    `).join('');
}

// --- Management Logic ---
async function fetchVehicles() {
    try {
        const response = await fetch('/api/vehicles');
        const vehicles = await response.json();
        renderVehicles(vehicles);
    } catch (error) {
        console.error('Vehicles Error:', error);
    }
}

function renderVehicles(vehicles) {
    vehiclesBody.innerHTML = vehicles.map(v => `
        <tr>
            <td><strong>${v.plate_number}</strong></td>
            <td>${v.owner_name || '<small class="opacity-4">N/A</small>'}</td>
            <td>
                <span class="presence-tag ${v.is_inside ? 'inside' : 'outside'}">
                    ${v.is_inside ? 'INSIDE' : 'OUTSIDE'}
                </span>
            </td>
            <td>${new Date(v.date_added).toLocaleDateString()}</td>
            <td>
                <button onclick="removeVehicle('${v.plate_number}')" class="btn btn-danger btn-sm" style="padding: 0.4rem 0.8rem; font-size: 0.7rem;">Remove</button>
            </td>
        </tr>
    `).join('');
}

addVehicleForm.onsubmit = async (e) => {
    e.preventDefault();
    const plate = document.getElementById('plate_number').value;
    const owner = document.getElementById('owner_name').value;

    try {
        const response = await fetch('/api/vehicles', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ plate_number: plate, owner_name: owner })
        });

        if (response.ok) {
            showModal({
                type: 'success',
                title: 'Vehicle Added',
                message: `Plate ${plate} has been successfully authorized.`
            });
            addVehicleForm.reset();
            fetchVehicles();
        } else {
            const err = await response.json();
            showModal({
                type: 'error',
                title: 'Registration Failed',
                message: err.detail || 'Could not add vehicle.'
            });
        }
    } catch (e) {
        showModal({
            type: 'error',
            title: 'System Error',
            message: 'Connection failed. Please check if the server is running.'
        });
    }
};

async function removeVehicle(plateNumber) {
    showModal({
        type: 'confirm',
        title: 'Revoke Access',
        message: `Are you sure you want to remove ${plateNumber}? This will permanently disable their gate access.`,
        onConfirm: async () => {
            try {
                const response = await fetch(`/api/vehicles/${plateNumber}`, {
                    method: 'DELETE'
                });
                
                if (response.ok) {
                    updateStatus();
                    fetchVehicles();
                }
            } catch (error) {
                console.error('Error removing vehicle:', error);
            }
        }
    });
}

/**
 * Enhanced Modal Utility
 * @param {Object} config {type, title, message, onConfirm}
 * Types: 'success', 'error', 'confirm'
 */
function showModal({ type, title, message, onConfirm }) {
    modalBox.className = `modal-box ${type}`;
    modalTitle.textContent = title;
    modalMessage.textContent = message;
    
    // Configure buttons
    if (type === 'confirm') {
        modalCancelBtn.style.display = 'block';
        modalConfirmBtn.textContent = 'Confirm';
        modalConfirmBtn.className = 'btn btn-danger';
    } else {
        modalCancelBtn.style.display = 'none';
        modalConfirmBtn.textContent = 'OK';
        modalConfirmBtn.className = 'btn btn-primary';
    }
    
    modalOverlay.classList.add('active');
    currentModalCallback = onConfirm;
}

function hideModal() {
    modalOverlay.classList.remove('active');
    currentModalCallback = null;
}

modalConfirmBtn.onclick = () => {
    if (currentModalCallback) currentModalCallback();
    hideModal();
};

modalCancelBtn.onclick = () => {
    hideModal();
};

// Close modal on escape
window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') hideModal();
});

btnStartIn.onclick = () => startCamera('IN');

// --- Camera Control Logic ---
async function startCamera(direction) {
    try {
        const response = await fetch(`/api/scanner/start?direction=${direction}`, {
            method: 'POST'
        });
        
        if (response.ok) {
            updateCameraStatus();
        } else {
            const err = await response.json();
            showModal({
                type: 'error',
                title: 'Camera Error',
                message: err.detail || 'Could not start camera.'
            });
        }
    } catch (e) {
        console.error('Start Camera Error:', e);
    }
}

async function stopCamera() {
    try {
        await fetch('/api/scanner/stop', { method: 'POST' });
        updateCameraStatus();
    } catch (e) {
        console.error('Stop Camera Error:', e);
    }
}

async function updateCameraStatus() {
    try {
        const response = await fetch('/api/scanner/status');
        const data = await response.json();
        
        if (data.is_running) {
            cameraStatusLabel.textContent = `LIVE: ${data.direction} Camera Active`;
            cameraStatusLabel.className = 'status-tag authorized';
            btnStartIn.style.display = 'none';
            btnStartOut.style.display = 'none';
            btnStopCamera.style.display = 'block';
        } else {
            cameraStatusLabel.textContent = 'Camera Offline';
            cameraStatusLabel.className = 'status-tag';
            btnStartIn.style.display = 'block';
            btnStartOut.style.display = 'block';
            btnStopCamera.style.display = 'none';
        }
    } catch (e) {
        console.error('Camera Status Error:', e);
    }
}

btnStartIn.onclick = () => startCamera('IN');
btnStartOut.onclick = () => startCamera('OUT');
btnStopCamera.onclick = () => stopCamera();

// Initial polling
setInterval(updateCameraStatus, 3000);
updateCameraStatus();

// --- Initialize ---
async function controlGate(action) {
    try {
        const response = await fetch(`/api/gate/${action}`, { method: 'POST' });
        if (response.ok) updateStatus();
    } catch (error) {
        console.error(`Gate ${action} Error:`, error);
    }
}

btnOpen.onclick = () => controlGate('open');
btnClose.onclick = () => controlGate('close');

// Run
updateStatus();
setInterval(updateStatus, 2000);
