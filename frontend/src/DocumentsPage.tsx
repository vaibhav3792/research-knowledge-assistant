import { useRef, useState } from 'react'
import axios from 'axios'
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  File,
  FileText,
  FileUp,
  FolderOpen,
  LoaderCircle,
  ShieldCheck,
  Upload,
  X,
} from 'lucide-react'

import './App.css'

type UploadResponse = {
  document_id: string
  filename: string
  chunk_count: number
  skipped: boolean
  message: string
}

type UploadedDocument = UploadResponse & {
  uploadedAt: string
}

const MAX_FILE_SIZE = 10 * 1024 * 1024

function getErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    if (typeof detail === 'string') return detail
    if (!error.response) {
      return 'Could not connect to the API. Check that the backend server is running.'
    }
  }

  return 'Something went wrong while uploading this document. Please try again.'
}

export default function DocumentsPage() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [documents, setDocuments] = useState<UploadedDocument[]>([])
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const uploadFile = async (file?: File) => {
    if (!file || isUploading) return

    setErrorMessage('')
    setSuccessMessage('')
    setProgress(0)

    const extension = file.name.split('.').pop()?.toLowerCase()

    if (!['pdf', 'txt'].includes(extension ?? '')) {
      setErrorMessage('Unsupported file type. Please choose a PDF or TXT file.')
      return
    }

    if (file.size === 0) {
      setErrorMessage('This file is empty. Please choose another file.')
      return
    }

    if (file.size > MAX_FILE_SIZE) {
      setErrorMessage('This file exceeds the 10 MB upload limit.')
      return
    }

    const formData = new FormData()
    formData.append('file', file)

    setIsUploading(true)

    try {
      const response = await axios.post<UploadResponse>(
        '/api/v1/documents/upload',
        formData,
        {
          onUploadProgress: (event) => {
            if (event.total) {
              setProgress(Math.round((event.loaded / event.total) * 100))
            }
          },
        },
      )

      const result = response.data

      setDocuments((current) => {
        const withoutDuplicate = current.filter(
          (document) => document.document_id !== result.document_id,
        )

        return [
          {
            ...result,
            uploadedAt: new Date().toLocaleString(),
          },
          ...withoutDuplicate,
        ]
      })

      setSuccessMessage(
        result.skipped
          ? `${result.filename} is already in your library.`
          : `${result.filename} was uploaded and indexed successfully.`,
      )
      setProgress(100)
    } catch (error) {
      setErrorMessage(getErrorMessage(error))
    } finally {
      setIsUploading(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    void uploadFile(event.target.files?.[0])
  }

  const handleDrop = (event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setIsDragging(false)
    void uploadFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="page-content documents-page">
      <section className="documents-heading">
        <div>
          <span className="eyebrow">
            <span className="eyebrow-line" />
            YOUR KNOWLEDGE BASE
          </span>
          <h1>Build your library.</h1>
          <p>
            Bring your research together. Upload documents and turn them into a searchable
            knowledge base.
          </p>
        </div>
        <div className="documents-heading-icon">
          <FolderOpen size={29} strokeWidth={1.3} />
        </div>
      </section>

      <section className="upload-section">
        <div className="documents-section-heading">
          <div>
            <span className="eyebrow">ADD TO YOUR WORKSPACE</span>
            <h2>Upload a document.</h2>
          </div>
          <span className="section-note">PDF or TXT · Up to 10 MB</span>
        </div>

        <div
          className={`upload-dropzone ${isDragging ? 'upload-dropzone-active' : ''} ${isUploading ? 'upload-dropzone-disabled' : ''}`}
          onDragOver={(event) => {
            event.preventDefault()
            if (!isUploading) setIsDragging(true)
          }}
          onDragLeave={(event) => {
            event.preventDefault()
            setIsDragging(false)
          }}
          onDrop={handleDrop}
          role="region"
          aria-label="Document upload area"
        >
          <input
            ref={inputRef}
            className="visually-hidden"
            type="file"
            accept=".pdf,.txt,application/pdf,text/plain"
            onChange={handleFileChange}
            disabled={isUploading}
          />

          <div className="upload-icon">
            {isUploading ? (
              <LoaderCircle size={25} className="upload-spinner" />
            ) : (
              <FileUp size={25} strokeWidth={1.5} />
            )}
          </div>

          <h3>
            {isUploading ? 'Uploading your document...' : 'Bring your research in.'}
          </h3>
          <p>
            {isUploading
              ? 'Your document is being processed and indexed.'
              : 'Drag and drop a file here, or choose one from your device.'}
          </p>

          {!isUploading && (
            <button
              className="button-primary"
              type="button"
              onClick={() => inputRef.current?.click()}
            >
              <Upload size={15} />
              Choose a file
              <ArrowRight size={14} />
            </button>
          )}

          <span className="upload-formats">SUPPORTED FORMATS: PDF, TXT</span>

          {isUploading && (
            <div className="upload-progress">
              <div className="upload-progress-track">
                <div className="upload-progress-fill" style={{ width: `${progress}%` }} />
              </div>
              <span>{progress}%</span>
            </div>
          )}
        </div>

        {errorMessage && (
          <div className="upload-feedback upload-feedback-error" role="alert">
            <AlertCircle size={17} />
            <span>{errorMessage}</span>
            <button
              className="feedback-dismiss"
              onClick={() => setErrorMessage('')}
              aria-label="Dismiss error"
            >
              <X size={15} />
            </button>
          </div>
        )}

        {successMessage && (
          <div className="upload-feedback upload-feedback-success" role="status">
            <CheckCircle2 size={17} />
            <span>{successMessage}</span>
            <button
              className="feedback-dismiss"
              onClick={() => setSuccessMessage('')}
              aria-label="Dismiss message"
            >
              <X size={15} />
            </button>
          </div>
        )}
      </section>

      <section className="documents-library">
        <div className="documents-section-heading">
          <div>
            <span className="eyebrow">RECENTLY ADDED</span>
            <h2>Your uploaded documents.</h2>
          </div>
          <span className="section-note">
            {documents.length} {documents.length === 1 ? 'document' : 'documents'} this
            session
          </span>
        </div>

        {documents.length === 0 ? (
          <div className="documents-empty">
            <div className="documents-empty-icon">
              <FileText size={24} strokeWidth={1.4} />
            </div>
            <h3>Your library starts here.</h3>
            <p>
              Documents you upload during this session will appear here once they have
              been indexed.
            </p>
            <button
              className="text-action"
              onClick={() => inputRef.current?.click()}
              disabled={isUploading}
            >
              Add your first document <ArrowRight size={14} />
            </button>
          </div>
        ) : (
          <div className="documents-list">
            {documents.map((document) => (
              <article className="document-row" key={document.document_id}>
                <div className="document-file-icon">
                  <File size={20} />
                </div>
                <div className="document-file-copy">
                  <strong title={document.filename}>{document.filename}</strong>
                  <span>
                    {document.skipped
                      ? 'Already indexed · Duplicate upload'
                      : `${document.chunk_count} chunks indexed`}
                  </span>
                </div>
                <div className="document-status">
                  <CheckCircle2 size={15} />
                  <span>{document.skipped ? 'Already added' : 'Indexed'}</span>
                </div>
                <span className="document-date">{document.uploadedAt}</span>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="documents-info">
        <div className="documents-info-icon">
          <ShieldCheck size={19} />
        </div>
        <div>
          <strong>Your research stays grounded.</strong>
          <p>
            Uploaded documents are processed by your research assistant. Answers can
            reference the indexed passages from your sources.
          </p>
        </div>
      </section>

      <footer className="page-footer">
        <span>FOLIO — A SPACE FOR THOUGHTFUL RESEARCH</span>
        <span>
          BUILT FOR CURIOSITY <span className="footer-star">✳</span>
        </span>
      </footer>
    </div>
  )
}
