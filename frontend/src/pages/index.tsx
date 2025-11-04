import { useState, useRef, useEffect } from 'react'
import Head from 'next/head'
import ChatInterface from '../components/ChatInterface'
import DocumentUpload from '../components/DocumentUpload'
import Sidebar from '../components/Sidebar'

export default function Home() {
  const [isUploadOpen, setIsUploadOpen] = useState(false)
  const [documents, setDocuments] = useState([])

  return (
    <>
      <Head>
        <title>RAG Assistant - Personal Document Search</title>
        <meta name="description" content="Personal RAG assistant for document search and chat" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <div className="flex h-screen bg-gray-50">
        {/* Sidebar */}
        <Sidebar 
          documents={documents}
          onUploadClick={() => setIsUploadOpen(true)}
        />

        {/* Main Chat Area */}
        <div className="flex-1 flex flex-col">
          <ChatInterface />
        </div>

        {/* Document Upload Modal */}
        {isUploadOpen && (
          <DocumentUpload 
            onClose={() => setIsUploadOpen(false)}
            onUploadSuccess={(newDocs) => {
              setDocuments(prev => [...prev, ...newDocs])
              setIsUploadOpen(false)
            }}
          />
        )}
      </div>
    </>
  )
}
