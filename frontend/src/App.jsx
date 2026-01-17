import { useState, useEffect } from 'react'
import axios from 'axios'
import { Upload, MessageSquare, FileText, Trash2, Settings, X } from 'lucide-react'
import FileUpload from './components/FileUpload'
import ChatInterface from './components/ChatInterface'
import FileList from './components/FileList'
import ApiKeyModal from './components/ApiKeyModal'
import SuccessDialog from './components/SuccessDialog'
import DeleteDialog from './components/DeleteDialog'

const API_BASE = '/api'

function App() {
  const [apiKey, setApiKey] = useState(localStorage.getItem('openai_api_key') || '')
  const [showApiKeyModal, setShowApiKeyModal] = useState(!apiKey)
  const [files, setFiles] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(false)
  const [showSuccessDialog, setShowSuccessDialog] = useState(false)
  const [uploadedFilename, setUploadedFilename] = useState('')
  const [showDeleteDialog, setShowDeleteDialog] = useState(false)
  const [deletedFilename, setDeletedFilename] = useState('')

  useEffect(() => {
    if (apiKey) {
      fetchFiles()
      fetchStats()
    }
  }, [apiKey])

  const fetchFiles = async () => {
    try {
      const response = await axios.get(`${API_BASE}/files`)
      setFiles(response.data)
    } catch (error) {
      console.error('Error fetching files:', error)
    }
  }

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_BASE}/stats`)
      setStats(response.data)
    } catch (error) {
      console.error('Error fetching stats:', error)
    }
  }

  const handleFileUpload = async (file) => {
    setLoading(true)
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('api_key', apiKey || '')

      const response = await axios.post(`${API_BASE}/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      })

      await fetchFiles()
      await fetchStats()
      
      // Show success dialog
      setUploadedFilename(response.data.filename || file.name)
      setShowSuccessDialog(true)
    } catch (error) {
      if (error.code === 'ERR_NETWORK' || error.message.includes('Network Error')) {
        alert('Cannot connect to backend server. Please make sure the backend is running on http://localhost:8000')
      } else {
        alert(error.response?.data?.detail || error.message || 'Error uploading file')
      }
      console.error('Upload error:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDeleteFile = async (fileId) => {
    // Find the file name before deleting
    const fileToDelete = files.find(f => f.file_id === fileId)
    const fileName = fileToDelete ? fileToDelete.filename : 'Unknown'
    
    if (!confirm('Are you sure you want to delete this file?')) return

    try {
      await axios.delete(`${API_BASE}/files/${fileId}`)
      await fetchFiles()
      await fetchStats()
      
      // Show delete success dialog
      setDeletedFilename(fileName)
      setShowDeleteDialog(true)
    } catch (error) {
      alert(error.response?.data?.detail || 'Error deleting file')
    }
  }

  const handleApiKeySave = (key) => {
    setApiKey(key)
    localStorage.setItem('openai_api_key', key)
    setShowApiKeyModal(false)
  }

  if (!apiKey) {
    return (
      <ApiKeyModal
        isOpen={showApiKeyModal}
        onSave={handleApiKeySave}
        onClose={() => {}}
      />
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-800 flex items-center gap-2">
                <MessageSquare className="w-8 h-8 text-indigo-600" />
                Prabhu's Custom RAG
              </h1>
              <p className="text-gray-600 mt-1">Upload documents and chat with them using AI</p>
            </div>
            <button
              onClick={() => setShowApiKeyModal(true)}
              className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
            >
              <Settings className="w-5 h-5" />
              API Key
            </button>
          </div>

          {/* Stats */}
          {stats && (
            <div className="mt-6 grid grid-cols-2 md:grid-cols-4 gap-4">
              <div className="bg-blue-50 p-4 rounded-lg">
                <div className="text-sm text-gray-600">Total Files</div>
                <div className="text-2xl font-bold text-blue-600">{stats.total_files}</div>
              </div>
              <div className="bg-green-50 p-4 rounded-lg">
                <div className="text-sm text-gray-600">Total Size</div>
                <div className="text-2xl font-bold text-green-600">{stats.total_size_mb} MB</div>
              </div>
              <div className="bg-purple-50 p-4 rounded-lg">
                <div className="text-sm text-gray-600">Total Pages</div>
                <div className="text-2xl font-bold text-purple-600">{stats.total_pages}</div>
              </div>
              <div className="bg-orange-50 p-4 rounded-lg">
                <div className="text-sm text-gray-600">Total Characters</div>
                <div className="text-2xl font-bold text-orange-600">
                  {(stats.total_chars / 1000).toFixed(0)}K
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Upload & Files */}
          <div className="lg:col-span-1 space-y-6">
            <FileUpload onUpload={handleFileUpload} loading={loading} />
            <FileList files={files} onDelete={handleDeleteFile} />
          </div>

          {/* Right Column - Chat */}
          <div className="lg:col-span-2">
            <ChatInterface apiKey={apiKey} />
          </div>
        </div>
      </div>

      <ApiKeyModal
        isOpen={showApiKeyModal}
        onSave={handleApiKeySave}
        onClose={() => setShowApiKeyModal(false)}
      />

      <SuccessDialog
        isOpen={showSuccessDialog}
        filename={uploadedFilename}
        onClose={() => setShowSuccessDialog(false)}
      />

      <DeleteDialog
        isOpen={showDeleteDialog}
        filename={deletedFilename}
        onClose={() => setShowDeleteDialog(false)}
      />
    </div>
  )
}

export default App
