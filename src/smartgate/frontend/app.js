// --- Elements ---
const statusLabel = document.getElementById('status-label');
const gateIcon = document.getElementById('gate-icon');
const historyBody = document.getElementById('history-body');
const vehiclesBody = document.getElementById('vehicles-body');
const btnOpen = document.getElementById('btn-open');
const btnClose = document.getElementById('btn-close');
const addVehicleForm = document.getElementById('add-vehicle-form');
const navLinks = document.querySelectorAll('.nav-links li');
const tabPanes = document.querySelectorAll('.tab-pane');
const pageTitle = document.getElementById('page-title');
const pageSubtitle = document.getElementById('page-subtitle');

let currentTab = 'dashboard';

// --- Tab Switching ---
navLinks.forEach(link => {
    link.onclick = () => {
        const tab = link.getAttribute('data-tab');
        if (tab === currentTab) return;

        // Update Nav
        navLinks.forEach(l => l.classList.remove('active'));
        link.classList.add('active');

        // Update Panes
        tabPanes.forEach(p => p.classList.remove('active'));
        document.getElementById(`tab-${tab}`).classList.add('active');

        currentTab = tab;
        updateHeaderText(tab);
        
        if (tab === 'management') {
            fetchVehicles();
        } else {
            updateStatus();
        }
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
            <td>${new Date(v.date_added).toLocaleDateString()}</td>
            <td>
                <button onclick="removeVehicle('${v.plate_number}')" class="btn btn-danger btn-sm" style="padding: 0.4rem 0.8rem; font-size: 0.7rem;">Remove</button>
            </td>
        </tr>
    `).join('');
}

addVehicleForm.onsubmit = async (e) => {
    e.preventDefault();
    const plate = document.getElementById('plate-number').value;
    const owner = document.getElementById('owner-name').value;

    try {
        const response = await fetch('/api/vehicles', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ plate_number: plate, owner_name: owner })
        });
        
        if (response.ok) {
            addVehicleForm.reset();
            fetchVehicles();
        } else {
            const err = await response.json();
            alert(err.detail || 'Failed to authorize vehicle');
        }
    } catch (error) {
        console.error('Add Error:', error);
    }
};

async function removeVehicle(plate) {
    if (!confirm(`Revoke access for ${plate}?`)) return;
    try {
        const response = await fetch(`/api/vehicles/${plate}`, { method: 'DELETE' });
        if (response.ok) {
            fetchVehicles();
        }
    } catch (error) {
        console.error('Remove Error:', error);
    }
}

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
