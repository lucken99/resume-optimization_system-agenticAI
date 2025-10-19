// Configuration
const API_BASE_URL = 'http://localhost:8000/api';
let conversationId = null;
let userId = 'user_' + Math.random().toString(36).substr(2, 9);
let currentResume = null;
let versionCount = 1;
let eventSource = null;

// DOM Elements
const resumeFile = document.getElementById('resumeFile');
const fileName = document.getElementById('fileName');
const uploadBtn = document.getElementById('uploadBtn');
const uploadSection = document.getElementById('uploadSection');
const chatContainer = document.getElementById('chatContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const chatMessages = document.getElementById('chatMessages');
const typingIndicator = document.getElementById('typingIndicator');
const previewContent = document.getElementById('previewContent');
const versionBadge = document.getElementById('versionBadge');

// Workflow elements
const workflowPanel = document.getElementById('workflowPanel');
const workflowSteps = {
    routing: document.getElementById('step-routing'),
    agentSelection: document.getElementById('step-agent-selection'),
    processing: document.getElementById('step-processing'),
    complete: document.getElementById('step-complete')
};

// File selection
resumeFile.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = file.name;
        uploadBtn.style.display = 'inline-block';
    }
});

// Upload resume
uploadBtn.addEventListener('click', async () => {
    const file = resumeFile.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);
    formData.append('user_id', userId);
    if (conversationId) {
        formData.append('conversation_id', conversationId);
    }

    try {
        uploadBtn.disabled = true;
        uploadBtn.textContent = 'Uploading...';

        const response = await fetch(`${API_BASE_URL}/upload-resume`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed');

        const data = await response.json();
        conversationId = data.conversation_id;
        currentResume = data.resume_preview;

        // Show chat interface
        uploadSection.style.display = 'none';
        chatContainer.style.display = 'grid';
        previewContent.textContent = currentResume;

    } catch (error) {
        alert('Error uploading resume: ' + error.message);
        uploadBtn.disabled = false;
        uploadBtn.textContent = 'Upload';
    }
});

// Send message with streaming
sendBtn.addEventListener('click', () => sendMessageWithStream());
messageInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessageWithStream();
    }
});

async function sendMessageWithStream() {
    const message = messageInput.value.trim();
    if (!message) return;

    // Add user message to chat
    addMessage(message, 'user');
    messageInput.value = '';
    messageInput.style.height = 'auto';

    // Show workflow panel and reset steps
    showWorkflowPanel();
    resetWorkflowSteps();

    // Disable input
    sendBtn.disabled = true;
    messageInput.disabled = true;

    // Close any existing connection
    if (eventSource) {
        eventSource.close();
    }

    try {
        // Create request body
        const requestBody = {
            conversation_id: conversationId,
            user_id: userId,
            message: message,
            resume_content: currentResume
        };

        // Use fetch to POST, then connect EventSource
        // Note: EventSource doesn't support POST directly, so we'll use fetch API with streaming
        const response = await fetch(`${API_BASE_URL}/chat-stream`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'text/event-stream'
            },
            body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
            throw new Error('Stream connection failed');
        }

        // Read stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
            const { done, value } = await reader.read();

            if (done) break;

            // Decode chunk
            buffer += decoder.decode(value, { stream: true });

            // Process complete messages (SSE format: "data: {...}\n\n")
            const messages = buffer.split('\n\n');
            buffer = messages.pop(); // Keep incomplete message in buffer

            for (const msg of messages) {
                if (msg.startsWith('data: ')) {
                    const jsonStr = msg.substring(6);
                    try {
                        const data = JSON.parse(jsonStr);
                        handleStreamEvent(data);
                    } catch (e) {
                        console.error('Error parsing SSE:', e, jsonStr);
                    }
                }
            }
        }

    } catch (error) {
        console.error('Error:', error);
        addMessage('Sorry, there was an error processing your request. Please try again.', 'assistant');
        hideWorkflowPanel();
    } finally {
        sendBtn.disabled = false;
        messageInput.disabled = false;
    }
}

function handleStreamEvent(data) {
    console.log('Stream event:', data);

    const { step, message, progress, agent_type, reasoning, result, error } = data;

    // Update progress bar if exists
    updateProgressBar(progress);

    switch (step) {
        case 'initializing':
            updateWorkflowStep('routing', 'active', message);
            break;

        case 'routing':
            updateWorkflowStep('routing', 'active', message);
            break;

        case 'routing_complete':
            updateWorkflowStep('routing', 'complete', message);
            updateWorkflowStep('agentSelection', 'active',
                `🎯 ${formatAgentName(agent_type)}`);

            // Show reasoning if available
            if (reasoning) {
                updateWorkflowStep('agentSelection', 'complete',
                    `${formatAgentName(agent_type)}<br><small>${reasoning}</small>`);
            }
            break;

        case 'processing':
            updateWorkflowStep('agentSelection', 'complete', '✓ Agent Selected');
            updateWorkflowStep('processing', 'active', message);
            break;

        case 'finalizing':
            updateWorkflowStep('processing', 'complete', '✓ Processing Complete');
            updateWorkflowStep('complete', 'active', message);
            break;

        case 'complete':
            updateWorkflowStep('complete', 'complete', '✓ All Done!');

            // Add assistant message
            if (result) {
                addMessage(
                    result.message,
                    'assistant',
                    result.agent_used,
                    result.reasoning
                );

                // Update resume preview if changed
                if (result.updated_resume) {
                    currentResume = result.updated_resume;
                    previewContent.textContent = result.updated_resume;
                    versionCount++;
                    versionBadge.textContent = `v${versionCount}`;

                    // Flash animation
                    previewContent.classList.add('flash-update');
                    setTimeout(() => {
                        previewContent.classList.remove('flash-update');
                    }, 1000);
                }
            }

            // Hide workflow panel after delay
            setTimeout(() => {
                hideWorkflowPanel();
            }, 2000);
            break;

        case 'error':
            updateWorkflowStep('routing', 'error', '❌ Error occurred');
            addMessage(`Error: ${error}`, 'assistant');
            setTimeout(() => {
                hideWorkflowPanel();
            }, 3000);
            break;
    }
}

function updateWorkflowStep(stepName, status, message) {
    const step = workflowSteps[stepName];
    if (!step) return;

    // Remove all status classes
    step.classList.remove('pending', 'active', 'complete', 'error');

    // Add new status
    step.classList.add(status);

    // Update message if provided
    if (message) {
        const messageEl = step.querySelector('.step-message');
        if (messageEl) {
            messageEl.innerHTML = message;
        }
    }

    // Update icon
    const icon = step.querySelector('.step-icon');
    if (icon) {
        switch (status) {
            case 'pending':
                icon.textContent = '⏸';
                break;
            case 'active':
                icon.textContent = '⏳';
                icon.classList.add('spinning');
                break;
            case 'complete':
                icon.textContent = '✓';
                icon.classList.remove('spinning');
                break;
            case 'error':
                icon.textContent = '❌';
                icon.classList.remove('spinning');
                break;
        }
    }
}

function updateProgressBar(progress) {
    const progressBar = document.getElementById('workflow-progress');
    if (progressBar && progress !== undefined) {
        progressBar.style.width = progress + '%';
    }
}

function showWorkflowPanel() {
    workflowPanel.style.display = 'block';
    workflowPanel.classList.add('slide-in');
}

function hideWorkflowPanel() {
    workflowPanel.classList.add('slide-out');
    setTimeout(() => {
        workflowPanel.style.display = 'none';
        workflowPanel.classList.remove('slide-in', 'slide-out');
    }, 500);
}

function resetWorkflowSteps() {
    Object.values(workflowSteps).forEach(step => {
        step.classList.remove('active', 'complete', 'error');
        step.classList.add('pending');

        const icon = step.querySelector('.step-icon');
        if (icon) {
            icon.textContent = '⏸';
            icon.classList.remove('spinning');
        }
    });

    updateProgressBar(0);
}

function addMessage(content, role, agentType = null, reasoning = null) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}-message`;

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = content;

    if (role === 'assistant' && agentType) {
        const badge = document.createElement('div');
        badge.className = `agent-badge agent-${agentType.split('_')[0]}`;
        badge.textContent = formatAgentName(agentType);
        bubble.appendChild(document.createElement('br'));
        bubble.appendChild(badge);

        if (reasoning) {
            const reasoningDiv = document.createElement('div');
            reasoningDiv.className = 'reasoning-text';
            reasoningDiv.textContent = `💡 ${reasoning}`;
            bubble.appendChild(reasoningDiv);
        }
    }

    messageDiv.appendChild(bubble);
    chatMessages.appendChild(messageDiv);

    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function formatAgentName(agentType) {
    const names = {
        'company_research': '🏢 Company Research',
        'company_alignment': '🏢 Company Alignment',
        'job_matching': '📄 Job Matching',
        'job_description_match': '📄 Job Matching',
        'section_enhancement': '✨ Section Enhancement',
        'translation_localization': '🌍 Translation & Localization'
    };
    return names[agentType] || agentType.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

function sendSuggestion(text) {
    messageInput.value = text;
    messageInput.focus();
}

function togglePreview() {
    const preview = document.getElementById('resumePreview');
    preview.style.display = preview.style.display === 'none' ? 'block' : 'none';
}

// Auto-resize textarea
messageInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});