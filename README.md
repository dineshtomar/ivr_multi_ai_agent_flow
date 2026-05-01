# 🤖 Multi-Agent AI IVR Builder Platform

A production-ready demo system that uses a multi-agent AI pipeline (LangChain + OpenAI) to automatically generate intelligent IVR (Interactive Voice Response) flow configurations from text prompts or uploaded documents.

## 🎯 Overview

This platform demonstrates how multiple AI agents can collaborate to:
1. **Analyze** business requirements
2. **Design** IVR flow structures
3. **Validate** against business rules
4. **Optimize** for voice clarity and UX
5. **Export** production-ready JSON configuration

## 🏗️ Architecture

```
Frontend (Next.js 14 + React)
    │
    ▼
FastAPI Backend
    │
    ▼
LangChain Multi-Agent Pipeline
    ├── Requirement Analyzer Agent
    ├── Flow Designer Agent
    ├── Validation Agent
    ├── Optimization Agent
    └── Exporter Agent
    │
    ▼
Structured IVR JSON Output
```

## 🧠 Multi-Agent System

### Agent 1: Requirement Analyzer
- **Input**: Raw text / parsed document
- **Output**: Structured requirements (business type, intents, tone, language, entities)
- **Role**: Extract and categorize user needs

### Agent 2: Flow Designer
- **Input**: Analyzed requirements
- **Output**: IVR tree structure with nodes (menus, actions, routing)
- **Role**: Design complete IVR flow architecture

### Agent 3: Validation Agent
- **Input**: IVR flow
- **Checks**:
  - No missing branches
  - No dead ends
  - All options mapped
  - Best practices compliance
- **Output**: Validation report with corrections

### Agent 4: Optimization Agent
- **Input**: Validated IVR flow
- **Improvements**:
  - Voice clarity (conversational language)
  - Menu structure (max 5 options)
  - Retry mechanisms
  - Fallback handling
  - Exit options
- **Output**: Optimized flow with change log

### Agent 5: Exporter Agent
- **Input**: Optimized IVR flow
- **Output**: Twilio-like JSON configuration with training samples
- **Role**: Generate production-ready config

## 🛠️ Tech Stack

### Backend
- **Python 3.9+**
- **FastAPI** - Modern web framework
- **LangChain** - LLM orchestration
- **OpenAI GPT-4o-mini** - LLM model
- **Pydantic** - Data validation

### Frontend
- **Next.js 14** - React framework
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **React Flow** - IVR tree visualization
- **Axios** - HTTP client

### Document Parsing
- **PyPDF2** - PDF parsing
- **python-docx** - DOCX parsing

## 📁 Project Structure

```
ivr-multi-ai-agent-flow/
├── backend/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py              # Base agent class
│   │   ├── prompts.py           # Agent prompts
│   │   ├── requirement_analyzer.py
│   │   ├── flow_designer.py
│   │   ├── validator.py
│   │   ├── optimizer.py
│   │   └── exporter.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── ivr.py               # Pydantic schemas
│   ├── services/
│   │   ├── __init__.py
│   │   └── pipeline.py          # Pipeline orchestration
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── document_parser.py   # PDF/DOCX/TXT parsing
│   │   └── helpers.py           # Utility functions
│   ├── main.py                  # FastAPI app
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── globals.css
│   │   │   ├── layout.tsx
│   │   │   └── page.tsx         # Main UI
│   │   ├── components/
│   │   │   ├── FileUpload.tsx
│   │   │   ├── AgentSteps.tsx
│   │   │   ├── LogsPanel.tsx
│   │   │   ├── IVRTreeVisualization.tsx
│   │   │   ├── JSONViewer.tsx
│   │   │   └── index.ts
│   │   ├── lib/
│   │   │   └── utils.ts
│   │   └── services/
│   │       └── api.ts
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   ├── tailwind.config.js
│   └── postcss.config.js
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- OpenAI API key

### 1. Clone and Setup

```bash
cd /Users/macbook/Documents/Projects/ai/ivr-multi-ai-agent-flow
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# macOS/Linux:
source venv/bin/activate
# Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env
# Edit .env and add your OpenAI API key:
# OPENAI_API_KEY=your_openai_api_key_here
```

### 3. Start Backend

```bash
# Make sure you're in backend directory and venv is activated
python main.py
```

Backend will start at: `http://localhost:8000`
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### 4. Frontend Setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install


# Start development server
npm run dev

# Add any NEXT_PUBLIC_ACCESS_KEY to .env file 
```

Frontend will start at: `http://localhost:3000`

## 📖 Usage

### Web Interface

1. Open http://localhost:3000 in your browser
2. Enter your IVR requirements in the text area, or
3. Upload a document (PDF, DOCX, TXT)
4. Click "Generate IVR Flow"
5. Watch the multi-agent pipeline execute in real-time
6. View results in three tabs:
   - **Agent Steps**: See each agent's progress
   - **IVR Tree**: Visual flow diagram
   - **JSON Config**: Production-ready configuration

### API Endpoints

#### Generate from Text
```bash
curl -X POST http://localhost:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{"text": "We need an IVR for customer support. Options: check order status, track shipment, speak to agent, leave message."}'
```

#### Generate from File
```bash
curl -X POST http://localhost:8000/api/generate/upload \
  -F "file=@requirements.pdf" \
  -F "text=Additional context"
```

#### Check Status
```bash
curl http://localhost:8000/api/status/{session_id}
```

#### Download Config
```bash
curl http://localhost:8000/api/export/{session_id}/download
```

## 🧪 Example Input & Output

### Sample Input
```
We are an e-commerce company that needs an IVR system for customer support. 
Customers should be able to:
- Check order status
- Track shipments
- Request returns
- Speak to customer support
- Get product information

We want a professional and friendly tone.
```

### Sample Output (IVR Config Excerpt)
```json
{
  "version": "1.0",
  "flow": {
    "name": "E-commerce Support IVR",
    "start_node": "welcome",
    "nodes": [
      {
        "id": "welcome",
        "type": "menu",
        "message": "Welcome to our support line...",
        "options": [
          {"key": "1", "label": "Check order status", "next_node": "order_status"},
          {"key": "2", "label": "Track shipment", "next_node": "track_shipment"},
          {"key": "3", "label": "Request return", "next_node": "returns"},
          {"key": "4", "label": "Speak to agent", "next_node": "transfer_agent"},
          {"key": "5", "label": "Exit", "next_node": "exit"}
        ]
      }
    ]
  },
  "config": {
    "tasks": [...],
    "default": {...},
    "styling": {...}
  },
  "business_rules_applied": [
    "Max 5 options per menu - ENFORCED",
    "Max 3 depth levels - ENFORCED",
    "Retry logic included - ENFORCED",
    "Exit option included - ENFORCED",
    "Fallback after 2 invalid attempts - ENFORCED"
  ]
}
```

## 📋 Business Rules (Enforced)

The system automatically enforces these IVR best practices:

| Rule | Description |
|------|-------------|
| **Max 5 Options** | No menu can have more than 5 options |
| **Max 3 Depth** | IVR tree depth limited to 3 levels |
| **Retry Option** | Every menu has retry logic after invalid input |
| **Exit Option** | Users can always exit the call |
| **Fallback** | After 2 invalid attempts, route to fallback |
| **No Dead Ends** | Every path must lead to resolution |

## 🔧 Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key |
| `PORT` | No | Backend port (default: 8000) |
| `HOST` | No | Backend host (default: 0.0.0.0) |

### LLM Model

The system uses `gpt-4o-mini` by default for optimal cost/performance balance. You can change this in `backend/agents/base.py`.

## 🎨 Features

- ✅ **Multi-agent pipeline** with structured outputs
- ✅ **Document parsing** (PDF, DOCX, TXT)
- ✅ **Real-time agent logging**
- ✅ **IVR tree visualization** with React Flow
- ✅ **JSON config viewer** with syntax highlighting
- ✅ **One-click download** of configuration
- ✅ **Business rule validation**
- ✅ **Auto-retry on LLM failures**

## 🚫 Phase-1 Limitations

As per requirements, this demo does NOT include:
- ❌ Twilio/Exotel API integration
- ❌ Authentication/authorization
- ❌ Database persistence
- ❌ Production deployment setup

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check Python version
python --version  # Should be 3.9+

# Check OpenAI API key
echo $OPENAI_API_KEY  # Should show your key
```

### Frontend can't connect to backend
```bash
# Check backend is running
curl http://localhost:8000/health

# Verify next.config.js has correct proxy settings
```

### LLM errors
- Verify your OpenAI API key is valid
- Check you have credits available
- Review rate limits on your OpenAI account

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

This is a demo project. For production use, consider:
- Adding authentication
- Implementing caching for similar requests
- Adding more agent retry logic
- Creating custom node types
- Integrating with actual telephony APIs

## 📞 Support

For issues or questions:
1. Check the logs panel in the UI
2. Review agent outputs in the API response
3. Check the FastAPI docs at `/docs`

---

**Built with ❤️ using LangChain, FastAPI, and Next.js**
