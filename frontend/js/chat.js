/**
 * Chat Module
 * ============
 * Handles chat message rendering, sending, and UI state management.
 * This is the core interaction module.
 */

const Chat = {
    sessionId: null,
    messageCount: 0,
    isLoading: false,
    emotionHistory: [],

    // DOM references (set in init)
    elements: {},

    /**
     * Initialize the chat module.
     */
    init() {
        this.elements = {
            messages: document.getElementById('chatMessages'),
            input: document.getElementById('chatInput'),
            sendBtn: document.getElementById('btnSend'),
            welcomeScreen: document.getElementById('welcomeScreen'),
            charCount: document.getElementById('charCount'),
            infoStrategy: document.getElementById('infoStrategy'),
            infoConfidence: document.getElementById('infoConfidence'),
            infoMessages: document.getElementById('infoMessages'),
            infoTrend: document.getElementById('infoTrend'),
            emotionTimeline: document.getElementById('emotionTimeline'),
        };

        this.setupEventListeners();
        this.createSession();
    },

    /**
     * Set up all event listeners.
     */
    setupEventListeners() {
        const { input, sendBtn } = this.elements;

        // Send button
        sendBtn.addEventListener('click', () => this.sendMessage());

        // Textarea: Enter to send, Shift+Enter for newline
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Auto-resize textarea
        input.addEventListener('input', () => {
            this.updateCharCount();
            this.updateSendButton();
            this.autoResizeInput();
        });

        // Welcome card prompts
        document.querySelectorAll('.welcome-card').forEach(card => {
            card.addEventListener('click', () => {
                const prompt = card.getAttribute('data-prompt');
                if (prompt) {
                    input.value = prompt;
                    this.updateSendButton();
                    this.sendMessage();
                }
            });
        });
    },

    /**
     * Create a new session via the API.
     */
    async createSession() {
        try {
            const data = await API.createSession();
            this.sessionId = data.session_id;
            this.messageCount = 0;
            this.emotionHistory = [];
            console.log(`📋 Session created: ${this.sessionId}`);
        } catch (error) {
            console.error('Failed to create session:', error);
            // Generate a local session ID as fallback
            this.sessionId = 'local-' + Date.now().toString(36);
        }
    },

    /**
     * Send the current input as a message.
     */
    async sendMessage() {
        const { input } = this.elements;
        const text = input.value.trim();

        if (!text || this.isLoading) return;

        // Clear input and reset
        input.value = '';
        this.updateCharCount();
        this.updateSendButton();
        this.autoResizeInput();

        // Hide welcome screen
        this.hideWelcome();

        // Render user message
        this.renderUserMessage(text);

        // Show typing indicator
        this.showTypingIndicator();

        // Set loading state
        this.isLoading = true;

        try {
            // Send to API
            const response = await API.sendMessage(text, this.sessionId);

            // Update session ID (in case it was auto-generated)
            this.sessionId = response.session_id;
            this.messageCount++;

            // Remove typing indicator & render response
            this.hideTypingIndicator();
            this.renderAssistantMessage(response);

            // Update sidebar info
            this.updateSessionInfo(response);

            // Track emotion
            this.emotionHistory.push({
                primary_emotion: response.emotion,
                intensity: response.emotion_intensity,
                timestamp: response.timestamp,
            });
            EmotionUI.renderTimeline(this.emotionHistory, this.elements.emotionTimeline);

        } catch (error) {
            console.error('Send message error:', error);
            this.hideTypingIndicator();
            this.renderErrorMessage(
                'I\'m having trouble connecting right now. Please try again in a moment. ' +
                'If you\'re in crisis, please call 988.'
            );
        } finally {
            this.isLoading = false;
        }
    },

    /**
     * Render a user message bubble.
     * @param {string} text
     */
    renderUserMessage(text) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const html = `
            <div class="message user">
                <div class="message-avatar">😊</div>
                <div class="message-content">
                    <div class="message-bubble">
                        <p>${this.escapeHtml(text)}</p>
                    </div>
                    <div class="message-meta">
                        <span class="message-time">${time}</span>
                    </div>
                </div>
            </div>
        `;
        this.appendMessage(html);
    },

    /**
     * Render an assistant response message with metadata.
     * @param {Object} response - Full API response
     */
    renderAssistantMessage(response) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const formattedText = this.formatMarkdown(response.text);
        const emotionBadge = EmotionUI.createBadge(response.emotion, response.emotion_intensity);
        const strategyDisplay = EmotionUI.getStrategyDisplay(response.therapy_strategy);
        const confidencePercent = Math.round((response.confidence?.overall || 0) * 100);
        const isCrisis = response.is_crisis;
        const bubbleClass = isCrisis ? 'message-bubble crisis' : 'message-bubble';

        let resourcesHtml = '';
        if (response.resources && response.resources.length > 0) {
            resourcesHtml = `
                <div class="crisis-resources">
                    ${response.resources.map(r => `<p>${this.escapeHtml(r)}</p>`).join('')}
                </div>
            `;
        }

        const html = `
            <div class="message assistant">
                <div class="message-avatar">🧠</div>
                <div class="message-content">
                    <div class="${bubbleClass}">
                        ${formattedText}
                        ${resourcesHtml}
                    </div>
                    <div class="message-meta">
                        ${emotionBadge}
                        <span class="strategy-badge">${strategyDisplay}</span>
                        <span class="confidence-badge" title="Response confidence">⚡ ${confidencePercent}%</span>
                        <span class="message-time">${time}</span>
                    </div>
                </div>
            </div>
        `;
        this.appendMessage(html);
    },

    /**
     * Render an error message.
     * @param {string} text
     */
    renderErrorMessage(text) {
        const html = `
            <div class="message assistant">
                <div class="message-avatar">⚠️</div>
                <div class="message-content">
                    <div class="message-bubble crisis">
                        <p>${this.escapeHtml(text)}</p>
                    </div>
                </div>
            </div>
        `;
        this.appendMessage(html);
    },

    /**
     * Show typing indicator.
     */
    showTypingIndicator() {
        const html = `
            <div class="typing-indicator" id="typingIndicator">
                <div class="message-avatar" style="background: var(--gradient-primary); box-shadow: 0 0 12px var(--accent-primary-glow); width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 1rem;">🧠</div>
                <div class="typing-dots">
                    <span></span><span></span><span></span>
                </div>
            </div>
        `;
        this.elements.messages.insertAdjacentHTML('beforeend', html);
        this.scrollToBottom();
    },

    /**
     * Hide typing indicator.
     */
    hideTypingIndicator() {
        const indicator = document.getElementById('typingIndicator');
        if (indicator) indicator.remove();
    },

    /**
     * Append message HTML and scroll to bottom.
     * @param {string} html
     */
    appendMessage(html) {
        this.elements.messages.insertAdjacentHTML('beforeend', html);
        this.scrollToBottom();
    },

    /**
     * Scroll chat to the bottom.
     */
    scrollToBottom() {
        const { messages } = this.elements;
        requestAnimationFrame(() => {
            messages.scrollTop = messages.scrollHeight;
        });
    },

    /**
     * Hide the welcome screen.
     */
    hideWelcome() {
        const ws = this.elements.welcomeScreen;
        if (ws) ws.classList.add('hidden');
    },

    /**
     * Show the welcome screen (for new sessions).
     */
    showWelcome() {
        const ws = this.elements.welcomeScreen;
        if (ws) ws.classList.remove('hidden');
    },

    /**
     * Start a new session (clear chat, show welcome).
     */
    async newSession() {
        // Clear messages (keep welcome screen)
        const { messages } = this.elements;
        messages.innerHTML = '';

        // Re-add welcome screen
        messages.innerHTML = `
            <div class="welcome-screen" id="welcomeScreen">
                <div class="welcome-icon">🧠</div>
                <h2>Welcome to Serenity</h2>
                <p>I'm your AI mental health support companion. I'm here to listen,
                help you explore your feelings, and share coping strategies.</p>
                <div class="welcome-cards">
                    <button class="welcome-card" data-prompt="I've been feeling really anxious lately">
                        <span class="card-emoji">😰</span>
                        <span class="card-text">I've been feeling anxious</span>
                    </button>
                    <button class="welcome-card" data-prompt="I'm going through a tough time and need someone to talk to">
                        <span class="card-emoji">💙</span>
                        <span class="card-text">I need someone to talk to</span>
                    </button>
                    <button class="welcome-card" data-prompt="I want to learn some coping strategies for stress">
                        <span class="card-emoji">🌿</span>
                        <span class="card-text">Help me cope with stress</span>
                    </button>
                    <button class="welcome-card" data-prompt="I've been feeling lonely and isolated">
                        <span class="card-emoji">🤗</span>
                        <span class="card-text">I feel lonely</span>
                    </button>
                </div>
                <p class="welcome-disclaimer">
                    ⚕️ I'm an AI, not a therapist. For professional help, please consult a licensed mental health provider.
                </p>
            </div>
        `;

        // Re-bind welcome card listeners
        document.querySelectorAll('.welcome-card').forEach(card => {
            card.addEventListener('click', () => {
                const prompt = card.getAttribute('data-prompt');
                if (prompt) {
                    this.elements.input.value = prompt;
                    this.updateSendButton();
                    this.sendMessage();
                }
            });
        });

        this.elements.welcomeScreen = document.getElementById('welcomeScreen');

        // Create new session
        await this.createSession();

        // Reset sidebar info
        this.elements.infoStrategy.textContent = '—';
        this.elements.infoConfidence.textContent = '—';
        this.elements.infoMessages.textContent = '0';
        this.elements.infoTrend.textContent = '—';
        EmotionUI.renderTimeline([], this.elements.emotionTimeline);
    },

    /**
     * Update session info in the sidebar.
     * @param {Object} response
     */
    updateSessionInfo(response) {
        this.elements.infoStrategy.textContent = EmotionUI.getStrategyDisplay(response.therapy_strategy);
        const confidence = Math.round((response.confidence?.overall || 0) * 100);
        this.elements.infoConfidence.textContent = `${confidence}%`;
        this.elements.infoMessages.textContent = this.messageCount.toString();
    },

    /**
     * Update the emotion trend display.
     */
    async updateTrend() {
        if (!this.sessionId) return;
        try {
            const data = await API.getEmotionTimeline(this.sessionId);
            this.elements.infoTrend.textContent = EmotionUI.getTrendDisplay(data.trend);
        } catch {
            // Silently fail — trend is non-critical
        }
    },

    /**
     * Update character count display.
     */
    updateCharCount() {
        const len = this.elements.input.value.length;
        this.elements.charCount.textContent = `${len} / 5000`;
    },

    /**
     * Enable/disable send button based on input.
     */
    updateSendButton() {
        const hasText = this.elements.input.value.trim().length > 0;
        this.elements.sendBtn.disabled = !hasText || this.isLoading;
    },

    /**
     * Auto-resize the textarea based on content.
     */
    autoResizeInput() {
        const { input } = this.elements;
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 150) + 'px';
    },

    /**
     * Basic markdown-like formatting for assistant responses.
     * Converts **bold**, line breaks, and lists.
     * @param {string} text
     * @returns {string} HTML
     */
    formatMarkdown(text) {
        if (!text) return '';

        let html = this.escapeHtml(text);

        // Bold: **text**
        html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

        // Italic: *text*
        html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

        // Bullet lists
        html = html.replace(/^[-•]\s+(.+)$/gm, '<li>$1</li>');
        html = html.replace(/(<li>.*<\/li>\n?)+/gs, '<ul>$&</ul>');

        // Numbered lists
        html = html.replace(/^\d+\.\s+(.+)$/gm, '<li>$1</li>');

        // Paragraphs (double newlines)
        html = html.split(/\n\n+/).map(p => `<p>${p.trim()}</p>`).join('');

        // Single newlines within paragraphs → <br>
        html = html.replace(/(?<!<\/li>)\n(?!<)/g, '<br>');

        return html;
    },

    /**
     * Escape HTML entities to prevent XSS.
     * @param {string} text
     * @returns {string}
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },
};
