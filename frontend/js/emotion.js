/**
 * Emotion Visualization Module
 * ==============================
 * Handles emotion-related UI: colors, badges, timeline rendering,
 * and emoji mappings.
 */

const EmotionUI = {
    /**
     * Emotion → Emoji mapping for display
     */
    EMOJI_MAP: {
        sadness:    '😢',
        anxiety:    '😰',
        anger:      '😠',
        fear:       '😨',
        joy:        '😊',
        loneliness: '🥺',
        shame:      '😔',
        guilt:      '😞',
        confusion:  '🤔',
        love:       '❤️',
        surprise:   '😲',
        neutral:    '😐',
    },

    /**
     * Emotion → CSS color variable mapping
     */
    COLOR_MAP: {
        sadness:    '#60a5fa',
        anxiety:    '#fbbf24',
        anger:      '#f87171',
        fear:       '#c084fc',
        joy:        '#6ee7b7',
        loneliness: '#818cf8',
        shame:      '#f9a8d4',
        guilt:      '#fb923c',
        confusion:  '#a78bfa',
        love:       '#fb7185',
        surprise:   '#67e8f9',
        neutral:    '#94a3b8',
    },

    /**
     * Get the emoji for an emotion.
     * @param {string} emotion
     * @returns {string}
     */
    getEmoji(emotion) {
        return this.EMOJI_MAP[emotion] || '😐';
    },

    /**
     * Get the color for an emotion.
     * @param {string} emotion
     * @returns {string}
     */
    getColor(emotion) {
        return this.COLOR_MAP[emotion] || '#94a3b8';
    },

    /**
     * Create an emotion badge HTML element.
     * @param {string} emotion
     * @param {number} intensity
     * @returns {string} HTML string
     */
    createBadge(emotion, intensity) {
        const emoji = this.getEmoji(emotion);
        const cssClass = `emotion-${emotion}`;
        return `<span class="emotion-badge ${cssClass}" title="Detected emotion: ${emotion} (intensity ${intensity}/10)">
            ${emoji} ${emotion} · ${intensity}/10
        </span>`;
    },

    /**
     * Render the emotion timeline in the sidebar.
     * @param {Array} emotions - Array of {primary_emotion, intensity, timestamp}
     * @param {HTMLElement} container - Container element
     */
    renderTimeline(emotions, container) {
        if (!emotions || emotions.length === 0) {
            container.innerHTML = '<p class="empty-state">Start chatting to see your emotion timeline</p>';
            return;
        }

        // Show last 15 emotions
        const recent = emotions.slice(-15);
        const html = recent.map(entry => {
            const emotion = entry.primary_emotion;
            const intensity = entry.intensity;
            const time = this.formatTime(entry.timestamp);
            const cssClass = `emotion-${emotion}`;

            return `
                <div class="emotion-entry ${cssClass}">
                    <div class="emotion-dot" style="background: ${this.getColor(emotion)}"></div>
                    <span class="emotion-label">${this.getEmoji(emotion)} ${emotion}</span>
                    <span class="emotion-intensity">${intensity}/10</span>
                </div>
            `;
        }).join('');

        container.innerHTML = html;

        // Scroll to bottom
        container.scrollTop = container.scrollHeight;
    },

    /**
     * Render an intensity bar visualization.
     * @param {number} intensity - 1-10
     * @param {string} color - CSS color
     * @returns {string} HTML string
     */
    renderIntensityBar(intensity, color) {
        const percentage = (intensity / 10) * 100;
        return `
            <div style="
                width: 60px; height: 4px;
                background: rgba(255,255,255,0.1);
                border-radius: 2px;
                overflow: hidden;
                display: inline-block;
                vertical-align: middle;
                margin-left: 6px;
            ">
                <div style="
                    width: ${percentage}%;
                    height: 100%;
                    background: ${color};
                    border-radius: 2px;
                    transition: width 0.3s ease;
                "></div>
            </div>
        `;
    },

    /**
     * Format a Unix timestamp to a readable time string.
     * @param {number} timestamp
     * @returns {string}
     */
    formatTime(timestamp) {
        const date = new Date(timestamp * 1000);
        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    },

    /**
     * Get a trend indicator string.
     * @param {string|null} trend
     * @returns {string}
     */
    getTrendDisplay(trend) {
        switch (trend) {
            case 'improving': return '📈 Improving';
            case 'declining': return '📉 Declining';
            case 'stable': return '➡️ Stable';
            default: return '—';
        }
    },

    /**
     * Get a strategy display label.
     * @param {string} strategy
     * @returns {string}
     */
    getStrategyDisplay(strategy) {
        switch (strategy) {
            case 'cbt': return '🧩 CBT';
            case 'dbt': return '🌊 DBT';
            case 'supportive': return '💜 Supportive';
            case 'crisis_intervention': return '🆘 Crisis';
            default: return strategy || '—';
        }
    },
};
