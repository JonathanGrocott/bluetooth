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

# Download PDFs (start with 10-20, or remove --limit for all)
python scripts/download_specs.py --limit 20

# Process PDFs into chunks
python scripts/process_pdfs.py

# Load into ChromaDB
python scripts/load_vectorstore.py
```

### Run the Application

```bash
# Terminal 1: Start API server
python3 api/server.py

# Terminal 2: Start frontend
cd frontend && npm run dev
```

Open http://localhost:3000 in your browser!

## 🎯 Features

- **Natural Language Q&A**: Ask questions about Bluetooth specs in plain English
- **Source Citations**: Every answer includes references to specific specs and page numbers
- **Semantic Search**: ChromaDB vector database with 18K+ indexed chunks
- **Smart Filtering**: Only latest versions, excludes withdrawn/deprecated specs
- **Fast Responses**: OpenAI GPT-4 integration with sub-second search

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
│   ├── download_specs.py     # Download PDF files
│   ├── process_pdfs.py       # Extract text and create chunks
│   └── load_vectorstore.py   # Load chunks into ChromaDB
├── src/
│   ├── crawlers/             # Web scraping utilities
│   ├── processors/           # PDF processing and chunking
│   └── utils/                # ChromaDB wrapper
└── data/
    ├── cache/                # Spec metadata (JSON)
    ├── pdfs/                 # Downloaded PDFs (gitignored)
    ├── processed/            # Text chunks (gitignored)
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

### Customize Chunking

Edit `scripts/process_pdfs.py`:
```bash
python scripts/process_pdfs.py --chunk-size 1000 --chunk-overlap 200
```

### Change OpenAI Model

Edit `frontend/src/App.jsx`:
```javascript
model: 'gpt-4o-mini'  // or 'gpt-4', 'gpt-4-turbo'
```

### Adjust Search Results

Edit `frontend/src/App.jsx`:
```javascript
n_results: 5  // Number of chunks to retrieve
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

