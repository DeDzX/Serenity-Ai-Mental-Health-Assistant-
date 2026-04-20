/**
 * Main Application Module
 * ========================
 * Initializes all modules, handles global UI events (sidebar,
 * modals, disclaimers, profile), and ties everything together.
 */

document.addEventListener('DOMContentLoaded', () => {
    // ── Initialize Chat Module ──────────────────────────────
    Chat.init();

    // ── DOM References ──────────────────────────────────────
    const sidebar = document.getElementById('sidebar');
    const btnMenu = document.getElementById('btnMenu');
    const btnNewSession = document.getElementById('btnNewSession');
    const disclaimerBanner = document.getElementById('disclaimerBanner');
    const disclaimerClose = document.getElementById('disclaimerClose');

    // Name modal
    const nameModal = document.getElementById('nameModal');
    const nameInput = document.getElementById('nameInput');
    const btnEditName = document.getElementById('btnEditName');
    const btnSaveName = document.getElementById('btnSaveName');
    const btnCancelName = document.getElementById('btnCancelName');

    // Profile
    const profileName = document.getElementById('profileName');
    const profileStats = document.getElementById('profileStats');

    // Strategy buttons
    const strategyButtons = document.querySelectorAll('.strategy-btn');

    // ── Sidebar Toggle (Mobile) ─────────────────────────────
    let sidebarOverlay = document.createElement('div');
    sidebarOverlay.className = 'sidebar-overlay';
    document.body.appendChild(sidebarOverlay);

    function openSidebar() {
        sidebar.classList.add('open');
        sidebarOverlay.classList.add('active');
    }

    function closeSidebar() {
        sidebar.classList.remove('open');
        sidebarOverlay.classList.remove('active');
    }

    btnMenu.addEventListener('click', () => {
        if (sidebar.classList.contains('open')) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    sidebarOverlay.addEventListener('click', closeSidebar);

    // ── New Session ─────────────────────────────────────────
    btnNewSession.addEventListener('click', async () => {
        await Chat.newSession();
        closeSidebar();
    });

    // ── Disclaimer Banner ───────────────────────────────────
    disclaimerClose.addEventListener('click', () => {
        disclaimerBanner.classList.add('hidden');
    });

    // ── Name Modal ──────────────────────────────────────────
    btnEditName.addEventListener('click', () => {
        nameModal.classList.add('active');
        nameInput.value = profileName.textContent === 'Guest' ? '' : profileName.textContent;
        nameInput.focus();
    });

    btnCancelName.addEventListener('click', () => {
        nameModal.classList.remove('active');
    });

    btnSaveName.addEventListener('click', async () => {
        const name = nameInput.value.trim();
        if (name) {
            try {
                await API.updateName(name);
                profileName.textContent = name;
            } catch (error) {
                console.error('Failed to save name:', error);
                // Still update locally
                profileName.textContent = name;
            }
        }
        nameModal.classList.remove('active');
    });

    nameInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            btnSaveName.click();
        }
        if (e.key === 'Escape') {
            nameModal.classList.remove('active');
        }
    });

    // Click outside modal to close
    nameModal.addEventListener('click', (e) => {
        if (e.target === nameModal) {
            nameModal.classList.remove('active');
        }
    });

    // ── Strategy Selector ───────────────────────────────────
    strategyButtons.forEach(btn => {
        btn.addEventListener('click', async () => {
            // Update active state
            strategyButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Send preference to API
            const strategy = btn.getAttribute('data-strategy');
            if (strategy) {
                try {
                    await API.updateStrategy(strategy);
                } catch (error) {
                    console.error('Failed to update strategy:', error);
                }
            }
        });
    });

    // ── Load Profile ────────────────────────────────────────
    async function loadProfile() {
        try {
            const profile = await API.getProfile();
            if (profile.preferred_name) {
                profileName.textContent = profile.preferred_name;
            }
            profileStats.textContent = `${profile.total_sessions} sessions · ${profile.total_messages} msgs`;

            // Set active strategy button
            if (profile.preferred_strategy) {
                strategyButtons.forEach(btn => {
                    btn.classList.remove('active');
                    if (btn.getAttribute('data-strategy') === profile.preferred_strategy) {
                        btn.classList.add('active');
                    }
                });
            }
        } catch (error) {
            console.log('Profile not loaded (first run):', error.message);
        }
    }

    loadProfile();

    // ── Health Check ────────────────────────────────────────
    async function checkHealth() {
        const statusDot = document.querySelector('.status-dot');
        const statusText = document.querySelector('.status-text');

        try {
            const health = await API.healthCheck();
            if (statusDot) statusDot.style.background = 'var(--accent-green)';
            if (statusText) statusText.textContent = 'Online';

            if (!health.has_api_key) {
                console.warn('⚠️  No API key configured. Set OPENROUTER_API_KEY in .env');
            }
        } catch {
            if (statusDot) statusDot.style.background = 'var(--accent-red)';
            if (statusText) statusText.textContent = 'Offline';
        }
    }

    checkHealth();
    // Re-check every 30 seconds
    setInterval(checkHealth, 30000);

    // ── Update trend periodically ───────────────────────────
    setInterval(() => Chat.updateTrend(), 15000);

    // ── Focus input on load ─────────────────────────────────
    const chatInput = document.getElementById('chatInput');
    if (chatInput && window.innerWidth > 768) {
        chatInput.focus();
    }

    console.log('🧠 Serenity — Adaptive Mental Health AI Assistant initialized');
});
