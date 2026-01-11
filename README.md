# 🔵 Bluetooth Specification RAG

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Node.js 18+](https://img.shields.io/badge/node-18+-green.svg)](https://nodejs.org/)

AI-powered question-answering system for Bluetooth specifications using ChromaDB and OpenAI.

Ask questions in natural language and get answers backed by official Bluetooth documentation with source citations.

## 🚀 Quick Start

### Prerequisites

- Python 3.13+
- Node.js 18+
- OpenAI API key ([get one here](https://platform.openai.com/api-keys))

### Installation

```bash
# 1. Clone and setup Python environment
git clone https://github.com/JonathanGrocott/bluetooth.git
cd bluetooth
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install Python dependencies
pip install -r requirements.txt
playwright install

# 3. Install frontend dependencies
cd frontend
npm install
cd ..

# 4. Set your OpenAI API key
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### Build the Database

```bash
# Extract specification metadata (filters to latest versions only)
python scripts/extract_specs.py

# Download HTML specs (start with 5-10, with 2.5s delays)
python scripts/download_html_specs.py --limit 10

# Process HTML into semantic chunks with image extraction
python scripts/process_html.py

# Load into ChromaDB
python scripts/load_vectorstore.py --input-dir data/processed_html_enhanced
```

### Run the Application

```bash
# Activate env 
source venv/bin/activate  # On Windows: venv\Scripts\activate
# Terminal 1: Start API server
python3 api/server.py

# Terminal 2: Start frontend
cd frontend && npm run dev
```

Open http://localhost:3000 in your browser!

## 🎯 Features

- **Natural Language Q&A**: Ask questions about Bluetooth specs in plain English
- **Source Citations**: Every answer includes references to specific specs and sections
- **Visual Context**: Automatic extraction of diagrams, figures, and state machines
- **Semantic Search**: ChromaDB vector database with 15K+ indexed chunks
- **HTML Extraction**: Preserves document structure, tables, images, and hierarchy
- **Smart Filtering**: Only latest versions, excludes withdrawn/deprecated specs
- **Fast Responses**: OpenAI GPT-4 integration with sub-second search
- **Respectful Scraping**: Built-in rate limiting (2.5s delays) to be gentle on Bluetooth SIG servers

## 📊 Example Queries

- "How does Bluetooth pairing work?"
- "What are the security features in Bluetooth Low Energy?"
- "Explain the Audio/Video Remote Control Profile"
- "What is the maximum data rate for Bluetooth 5.0?"
- "How does the Alert Notification Service work?"

## 🏗️ Architecture

```
┌─────────────┐
│   React     │ ← User Interface (Port 3000)
│  Frontend   │
└──────┬──────┘
       │ HTTP/REST
┌──────▼──────┐
│   FastAPI   │ ← API Server (Port 8000)
│   Backend   │
└──────┬──────┘
       │
  ┌────▼────┐  ┌──────────┐
  │ ChromaDB│  │  OpenAI  │
  │  Vector │  │  GPT-4   │
  │  Store  │  │   API    │
  └─────────┘  └──────────┘
```

## 📁 Project Structure

```
bluetooth/
├── api/
│   └── server.py              # FastAPI backend with OpenAI integration
├── frontend/
│   ├── src/
│   │   ├── App.jsx           # React UI component
│   │   └── App.css           # Styles
│   └── package.json
├── scripts/
│   ├── extract_specs.py      # Scrape spec metadata from bluetooth.com
│   ├── download_html_specs.py # Download HTML specifications
│   ├── process_html.py       # Process HTML into semantic chunks with images
│   └── load_vectorstore.py   # Load chunks into ChromaDB
├── src/
│   ├── crawlers/             # Web scraping utilities
│   ├── processors/           # HTML processing and chunking
│   └── utils/                # ChromaDB wrapper
└── data/
    ├── cache/                # Spec metadata (JSON)
    ├── html/                 # Downloaded HTML specs (gitignored)
    ├── processed_html_enhanced/ # Processed chunks with images (gitignored)
    └── chroma/               # Vector database (gitignored)
```

## 🔧 API Endpoints

- `GET /` - Health check
- `GET /stats` - Vector store statistics
- `POST /query` - Query the RAG system
  ```json
  {
    "query": "Your question here",
    "n_results": 5,
    "model": "gpt-4o-mini"
  }
  ```

## 🛠️ Development

### Change OpenAI Model

Edit `frontend/src/App.jsx`:
```javascript
model: 'gpt-4o-mini'  // or 'gpt-4', 'gpt-4-turbo'
```

### Adjust Search Results

Edit `frontend/src/App.jsx`:
```javascript
n_results: 5  // Number of chunks to retrieve
```

## 🚀 Deployment

### Google Cloud Run

The project includes Docker support for easy deployment to Google Cloud Run:

```bash
# Build and deploy
./deploy-cloud-run.sh
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for complete deployment instructions including:
- Local Docker testing
- Google Cloud Run setup
- Secret Manager configuration
- Custom domains
- Monitoring and logs

### Other Platforms

The Dockerfile works with any container platform:
- Railway, Render, Fly.io
- AWS App Runner, Azure Container Apps
- DigitalOcean App Platform

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

Educational proof-of-concept for querying publicly available Bluetooth specifications.

## 🙏 Acknowledgments

- [Bluetooth SIG](https://www.bluetooth.com/) for public specifications
- [ChromaDB](https://www.trychroma.com/) for vector storage
- [OpenAI](https://openai.com/) for LLM capabilities

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.


- Bluetooth SIG for public specifications
- ChromaDB for vector storage
- OpenAI for LLM capabilities

