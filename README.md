# Prabhu's Custom RAG - Document Chat Application

A beautiful, open-source Retrieval-Augmented Generation (RAG) application that allows users to upload documents and chat with them using OpenAI's API. Built with React.js frontend and Python FastAPI backend.

## Features

- 📄 **Document Upload**: Upload PDF, DOCX, and TXT files
- 💬 **AI Chat**: Ask questions about your uploaded documents
- 🔍 **Semantic Search**: Uses vector embeddings for intelligent document retrieval
- 🎨 **Modern UI**: Clean, responsive interface built with React and Tailwind CSS
- 🔐 **Privacy First**: Your OpenAI API key is stored locally and never sent to our servers
- 📊 **Storage Management**: Track file usage with built-in statistics

## Limits

- **Max File Size**: 25 MB per file
- **Max Total Storage**: 200 MB
- **Max Pages**: 300 pages per document
- **Max Characters**: 3,000,000 characters per document

## Prerequisites

- Python 3.9 or higher
- Node.js 18 or higher
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

## Installation

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
- **Windows**:
```bash
venv\Scripts\activate
```
- **macOS/Linux**:
```bash
source venv/bin/activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

## Running the Application

### Start the Backend

From the `backend` directory:
```bash
python main.py
```

Or using uvicorn directly:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The backend will run on `http://localhost:8000`

### Start the Frontend

From the `frontend` directory:
```bash
npm run dev
```

The frontend will run on `http://localhost:3000`

## Usage

1. **Enter API Key**: When you first open the application, you'll be prompted to enter your OpenAI API key. This is stored locally in your browser.

2. **Upload Documents**: 
   - Click the upload area or drag and drop files
   - Supported formats: PDF, DOCX, TXT
   - Files are automatically processed and indexed

3. **Chat with Documents**:
   - Type your question in the chat interface
   - The AI will search through your documents and provide answers based on the content
   - Sources are automatically cited

4. **Manage Files**:
   - View all uploaded files in the file list
   - Delete files you no longer need
   - Monitor storage usage in the statistics panel

## Project Structure

```
custom-rag-v1/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration settings
│   ├── requirements.txt        # Python dependencies
│   ├── services/
│   │   ├── document_processor.py  # Document text extraction
│   │   ├── vector_store.py       # ChromaDB vector store
│   │   └── rag_service.py         # RAG chat implementation
│   └── uploads/                # Temporary file storage
│
└── frontend/
    ├── src/
    │   ├── App.jsx             # Main application component
    │   ├── components/
    │   │   ├── FileUpload.jsx  # File upload component
    │   │   ├── ChatInterface.jsx  # Chat UI component
    │   │   ├── FileList.jsx    # File list component
    │   │   └── ApiKeyModal.jsx # API key input modal
    │   └── main.jsx            # React entry point
    ├── package.json            # Node dependencies
    └── vite.config.js          # Vite configuration
```

## Configuration

You can modify the limits and settings in `backend/config.py`:

```python
MAX_FILE_MB: float = 25.0
MAX_TOTAL_MB: float = 200.0
MAX_PAGES: int = 300
MAX_CHARS: int = 3000000
CHUNK_SIZE: int = 1000
CHUNK_OVERLAP: int = 200
EMBEDDING_MODEL: str = "text-embedding-ada-002"
CHAT_MODEL: str = "gpt-3.5-turbo"
```

## How It Works

1. **Document Processing**: When you upload a file, it's processed to extract text and split into chunks
2. **Embedding Generation**: Text chunks are converted to vector embeddings using OpenAI's embedding model
3. **Vector Storage**: Embeddings are stored in ChromaDB for efficient similarity search
4. **Query Processing**: When you ask a question:
   - Your question is converted to an embedding
   - Similar document chunks are retrieved
   - The relevant context is sent to GPT along with your question
   - You receive an answer based on your documents

## API Endpoints

- `POST /api/upload` - Upload and process a document
- `POST /api/chat` - Send a chat message
- `GET /api/files` - Get list of uploaded files
- `DELETE /api/files/{file_id}` - Delete a file
- `GET /api/stats` - Get storage statistics

## Technologies Used

### Backend
- **FastAPI**: Modern Python web framework
- **ChromaDB**: Vector database for embeddings
- **OpenAI API**: For embeddings and chat completions
- **PyPDF2**: PDF text extraction
- **python-docx**: DOCX text extraction

### Frontend
- **React**: UI framework
- **Vite**: Build tool and dev server
- **Tailwind CSS**: Styling
- **Axios**: HTTP client
- **Lucide React**: Icons

## Contributing

This is an open-source project. Contributions are welcome! Please feel free to submit issues or pull requests.

## License

This project is open source and available under the MIT License.

## Disclaimer

This application uses OpenAI's API, which requires credits. Make sure you have sufficient credits in your OpenAI account. The application stores your API key locally in your browser - it never sends it to any server except OpenAI's API.

## Support

For issues, questions, or contributions, please open an issue on the GitHub repository.
