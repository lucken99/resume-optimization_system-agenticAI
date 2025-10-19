# 🎯 Resume Optimization System

An AI-powered conversational resume enhancement system using multi-agent architecture with real-time workflow visualization.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![CrewAI](https://img.shields.io/badge/CrewAI-Latest-orange.svg)
![LangChain](https://img.shields.io/badge/LangChain-Latest-purple.svg)

---

## ✨ Features

### Core Capabilities
- 🤖 **Multi-Agent System**: 4 specialized AI agents for different optimization tasks
- 🧠 **LLM-Based Router**: Intelligent intent detection using GPT-4
- 📡 **Real-Time Updates**: Server-Sent Events (SSE) for live workflow visualization
- 🔄 **Version Control**: Track all resume versions with change history
- 🌍 **Translation & Localization**: Translate resumes with cultural adaptation
- 📊 **Interactive UI**: Modern web interface with workflow progress tracking

### Specialized Agents
1. **Company Alignment Agent** - Research companies and optimize resumes for specific cultures
2. **Job Description Match Agent** - Analyze job requirements and optimize keyword matching
3. **Section Enhancement Agent** - Improve specific sections with metrics and action verbs
4. **Translation & Localization Agent** - Translate and adapt resumes for different countries

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    FRONTEND (UI)                         │
│  • Real-time workflow visualization                      │
│  • SSE event handling                                    │
│  • Resume preview & version management                   │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/REST API
                     ▼
┌─────────────────────────────────────────────────────────┐
│               FASTAPI BACKEND                            │
│  • /api/upload-resume                                    │
│  • /api/chat (synchronous)                               │
│  • /api/chat-stream (SSE streaming)                      │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│           ORCHESTRATION LAYER                            │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Router Agent (LLM-based Intent Detection)      │   │
│  │  • Analyzes user message                         │   │
│  │  • Extracts entities (company, language, etc.)   │   │
│  │  • Returns: agent_type + confidence + reasoning  │   │
│  └──────────────────┬───────────────────────────────┘   │
│                     │                                    │
│  ┌──────────────────▼───────────────────────────────┐   │
│  │         Crew Manager                             │   │
│  │  • Selects appropriate agent                     │   │
│  │  • Coordinates execution                         │   │
│  │  • Emits progress callbacks                      │   │
│  └──────────────────┬───────────────────────────────┘   │
└───────────────────┬─┴────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│                SPECIALIST AGENTS                         │
│  • Company Alignment Agent                               │
│  • Job Description Match Agent                           │
│  • Section Enhancement Agent                             │
│  • Translation & Localization Agent                      │
└─────────────────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│              SERVICES & DATA LAYER                       │
│  • Firebase (Conversation storage)                       │
│  • Pinecone (Vector database)                            │
│  • Parser Service (PDF/DOCX)                             │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 Prerequisites

- **Python**: 3.9 or higher
- **Node.js**: 14+ (for frontend development, optional)
- **API Keys**:
  - OpenAI API Key
  - Firebase credentials
  - Pinecone API Key
  - Serper API Key (for web search)

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/resume-optimization-system.git
cd resume-optimization-system
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux/Mac
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Required Packages

```bash
pip install fastapi uvicorn python-multipart
pip install crewai crewai-tools
pip install langchain langchain-openai
pip install firebase-admin pinecone-client
pip install python-docx PyPDF2
pip install python-dotenv pydantic-settings
```

---

## ⚙️ Configuration

### 1. Create `.env` File

Create a `.env` file in the project root:

```env
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
LLM_MODEL=gpt-4
LLM_TEMPERATURE=0.3

# Firebase Configuration
FIREBASE_DATABASE_URL=https://your-project-default-rtdb.firebaseio.com/

# Pinecone Configuration
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=resume-optimization

# Serper API (for web search)
SERPER_API_KEY=your_serper_api_key_here

# Server Configuration
HOST=0.0.0.0
PORT=8000
MAX_RESUME_SIZE_MB=5
```

### 2. Firebase Setup

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Create a new project
3. Enable Realtime Database
4. Download service account credentials JSON
5. Save as `firebase-credentials.json` in project root

### 3. Pinecone Setup

1. Sign up at [Pinecone](https://www.pinecone.io/)
2. Create a new index named `resume-optimization`
3. Copy your API key to `.env`

---

## 🎮 Usage

### Starting the Server

```bash
# Method 1: Using uvicorn directly
python -m uvicorn backend.main:app --reload

# Method 2: Using the main script
python -m backend.main

# Method 3: Without reload (better for SSE testing)
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### Accessing the Application

Open your browser and navigate to:
```
http://localhost:8000
```

### Using the System

1. **Upload Resume**
   - Click "Choose File"
   - Select PDF or DOCX resume
   - Click "Upload"

2. **Interact with AI**
   - Type your optimization request
   - Examples:
     - "Optimize my resume for Google"
     - "Match my resume to this job description: [paste JD]"
     - "Enhance my experience section with metrics"
     - "Translate my resume to Spanish"

3. **Watch the Workflow**
   - See real-time progress in the workflow panel
   - Track: Intent Detection → Agent Selection → Processing → Complete

4. **Review Changes**
   - Updated resume appears in the preview panel
   - Version badge updates (v1 → v2 → v3...)
   - All versions are saved in Firebase

---

## 📁 Project Structure

```
Resume_Optimization_System/
├── backend/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── company_research_agent.py
│   │   ├── job_matching_agent.py
│   │   ├── section_enhancement_agent.py
│   │   ├── translation_agent.py
│   │   
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   └── crew_manager.py
|    |  └── router.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── firebase_service.py
│   │   ├── parser_service.py
│   │   └── vector_service.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py
│   ├── config.py
│   └── main.py
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── .env
├── .gitignore
├── firebase-credentials.json
├── requirements.txt
└── README.md
```

---

## 📚 API Documentation

### Endpoints

#### 1. Upload Resume
```http
POST /api/upload-resume
Content-Type: multipart/form-data

Parameters:
- file: Resume file (PDF/DOCX)
- user_id: User identifier
- conversation_id: (optional) Existing conversation ID

Response:
{
  "conversation_id": "uuid",
  "message": "Resume uploaded successfully",
  "resume_preview": "..."
}
```

#### 2. Chat (Synchronous)
```http
POST /api/chat
Content-Type: application/json

Body:
{
  "conversation_id": "uuid",
  "user_id": "string",
  "message": "Optimize my resume for Google",
  "resume_content": "..." (optional)
}

Response:
{
  "conversation_id": "uuid",
  "message": "I've optimized your resume...",
  "agent_used": "company_alignment",
  "reasoning": "User wants company-specific optimization",
  "updated_resume": "...",
  "version_id": "uuid",
  "metadata": {}
}
```

#### 3. Chat Stream (SSE)
```http
POST /api/chat-stream
Content-Type: application/json
Accept: text/event-stream

Body: Same as /api/chat

Response: Server-Sent Events
data: {"step": "routing", "message": "Analyzing...", "progress": 15}

data: {"step": "routing_complete", "agent_type": "company_alignment", "confidence": 0.95}

data: {"step": "processing", "message": "Optimizing resume..."}

data: {"step": "complete", "result": {...}}
```

#### 4. Get Conversation
```http
GET /api/conversation/{conversation_id}

Response:
{
  "conversation_id": "uuid",
  "user_id": "string",
  "current_resume": "...",
  "messages": [...],
  "resume_versions": [...]
}
```

#### 5. Get Resume Versions
```http
GET /api/resume-versions/{conversation_id}

Response:
{
  "versions": [
    {
      "version_id": "uuid",
      "content": "...",
      "changes_summary": "...",
      "modified_by_agent": "company_alignment",
      "timestamp": "2025-01-01T00:00:00"
    }
  ]
}
```

#### 6. Health Check
```http
GET /api/health

Response:
{
  "status": "healthy",
  "timestamp": "2025-01-01T00:00:00"
}
```

---

## 🤖 Agents Overview

### 1. Router Agent
**Purpose**: Intelligent intent classification using LLM

**Capabilities**:
- Analyzes user messages in natural language
- Extracts entities (company names, job titles, languages)
- Returns agent selection with confidence score
- Provides reasoning for transparency

**Example**:
```
Input: "Optimize my resume for Google as a Senior Engineer"
Output: {
  "agent_type": "company_alignment",
  "confidence": 0.95,
  "reasoning": "User wants company-specific optimization",
  "entities": {"company_name": "Google", "job_title": "Senior Engineer"}
}
```

### 2. Company Alignment Agent
**Purpose**: Research companies and tailor resumes

**Tasks**:
1. Research company culture, values, and mission
2. Optimize resume to align with company culture
3. Emphasize relevant experiences

**Tools**: SerperDevTool (web search), ScrapeWebsiteTool

### 3. Job Description Match Agent
**Purpose**: Optimize resumes for specific job requirements

**Tasks**:
1. Analyze job description requirements
2. Calculate match score
3. Identify skill gaps
4. Optimize resume for ATS and keyword matching

### 4. Section Enhancement Agent
**Purpose**: Improve resume sections with metrics and action verbs

**Capabilities**:
- Add quantification (numbers, percentages)
- Use strong action verbs
- Show impact and results
- Enhance specific sections or full resume

### 5. Translation & Localization Agent
**Purpose**: Translate resumes while maintaining professional quality

**Tasks**:
1. Research target country resume conventions
2. Translate with cultural adaptation
3. Adjust date formats and terminology
4. Maintain professional tone

---

## 🔍 Real-Time Workflow Visualization

The system shows live progress through SSE:

```
Step 1: 🧠 Analyzing your request with Router Agent...
        ↓
Step 2: ✅ Selected: company_alignment (95% confidence)
        Reasoning: "User wants company-specific optimization"
        ↓
Step 3: 🔍 Researching Google culture and values...
        ↓
Step 4: ✍️ Optimizing resume for Google...
        ↓
Step 5: 💾 Saving results...
        ↓
Step 6: ✅ Complete! Resume optimized for Google!
```

---

## 🚀 Deployment

### Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t resume-optimizer .
docker run -p 8000:8000 --env-file .env resume-optimizer
```

### Cloud Deployment (Azure/AWS/GCP)

1. **Set environment variables** in cloud platform
2. **Upload `firebase-credentials.json`** securely
3. **Use managed database** services
4. **Enable HTTPS** with SSL certificate
5. **Set up monitoring** and logging

---




## 👥 Authors

- **Lalit Singh** - [GitHub](https://github.com/lucken99)

---

## 🙏 Acknowledgments

- [CrewAI](https://www.crewai.com/) for the multi-agent framework
- [LangChain](https://www.langchain.com/) for LLM orchestration
- [FastAPI](https://fastapi.tiangolo.com/) for the web framework
- [OpenAI](https://openai.com/) for GPT-4 API

---

