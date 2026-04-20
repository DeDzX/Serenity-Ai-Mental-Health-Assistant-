/**
 * API Client Module
 * ==================
 * Handles all communication with the FastAPI backend.
 * Provides clean async methods for each endpoint.
 */

const API = {
    BASE_URL: '/api',

    /**
     * Send a chat message and receive AI response.
     * @param {string} message - User's message text
     * @param {string|null} sessionId - Current session ID
     * @returns {Promise<Object>} Full response with metadata
     */
    async sendMessage(message, sessionId = null) {
        const body = { message };
        if (sessionId) body.session_id = sessionId;

        const response = await fetch(`${this.BASE_URL}/chat/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        if (!response.ok) {
            const error = await response.text();
            throw new Error(`Chat API error: ${response.status} — ${error}`);
        }

        return response.json();
    },

    /**
     * Create a new chat session.
     * @returns {Promise<Object>} { session_id, message }
     */
    async createSession() {
        const response = await fetch(`${this.BASE_URL}/chat/session`, {
            method: 'POST',
        });

        if (!response.ok) throw new Error('Failed to create session');
        return response.json();
    },

    /**
     * Get conversation history for a session.
     * @param {string} sessionId
     * @returns {Promise<Object>}
     */
    async getHistory(sessionId) {
        const response = await fetch(`${this.BASE_URL}/history/${sessionId}`);
        if (!response.ok) throw new Error('Failed to get history');
        return response.json();
    },

    /**
     * Get emotion timeline for a session.
     * @param {string} sessionId
     * @returns {Promise<Object>}
     */
    async getEmotionTimeline(sessionId) {
        const response = await fetch(`${this.BASE_URL}/history/${sessionId}/emotions`);
        if (!response.ok) throw new Error('Failed to get emotion timeline');
        return response.json();
    },

    /**
     * Get user profile summary.
     * @returns {Promise<Object>}
     */
    async getProfile() {
        const response = await fetch(`${this.BASE_URL}/profile/`);
        if (!response.ok) throw new Error('Failed to get profile');
        return response.json();
    },

    /**
     * Update user's preferred name.
     * @param {string} name
     * @returns {Promise<Object>}
     */
    async updateName(name) {
        const response = await fetch(`${this.BASE_URL}/profile/name`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name }),
        });

        if (!response.ok) throw new Error('Failed to update name');
        return response.json();
    },

    /**
     * Update user's preferred therapy strategy.
     * @param {string} strategy - "cbt", "dbt", "supportive", or "" for auto
     * @returns {Promise<Object>}
     */
    async updateStrategy(strategy) {
        if (!strategy) return; // Auto mode — no preference to set
        const response = await fetch(`${this.BASE_URL}/profile/strategy`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ strategy }),
        });

        if (!response.ok) throw new Error('Failed to update strategy');
        return response.json();
    },

    /**
     * Health check.
     * @returns {Promise<Object>}
     */
    async healthCheck() {
        const response = await fetch(`${this.BASE_URL}/health`);
        if (!response.ok) throw new Error('Backend not available');
        return response.json();
    },
};
