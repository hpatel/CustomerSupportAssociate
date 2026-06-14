import React, { useState, useCallback } from 'react';
import { UploadCloud, FileText, CheckCircle, AlertCircle, Database } from 'lucide-react';

export default function KnowledgeAdmin() {
  const [isDragging, setIsDragging] = useState(false);
  const [files, setFiles] = useState<{name: string, status: 'uploading' | 'success' | 'error'}[]>([]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const uploadFile = async (file: File) => {
    setFiles(prev => [...prev, { name: file.name, status: 'uploading' }]);
    
    // Abstracted upload logic hitting our new FastAPI background ingestion router
    const formData = new FormData();
    formData.append("file", file);

    try {
      // In production mode, VITE_API_URL handles Docker backend DNS
      const env = (import.meta as any).env;
      const apiUrl = env?.VITE_API_URL || 'http://localhost:8000';
      const response = await fetch(`${apiUrl}/api/admin/knowledge/upload`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        setFiles(prev => prev.map(f => f.name === file.name ? { ...f, status: 'success' } : f));
      } else {
        throw new Error("Upload failed");
      }
    } catch (error) {
      console.error(error);
      setFiles(prev => prev.map(f => f.name === file.name ? { ...f, status: 'error' } : f));
    }
  };

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const droppedFiles = Array.from(e.dataTransfer.files) as File[];
      droppedFiles.forEach((file: File) => {
        if (file.type === 'application/pdf' || file.name.endsWith('.md')) {
          uploadFile(file);
        } else {
          alert("System strictly accepts PDF / Markdown extensions for context ingestion.");
        }
      });
    }
  }, []);

  return (
    <div className="min-h-screen bg-[#f9f9f7] text-[#1a1a1a] p-8 font-sans selection:bg-[#1a1a1a] selection:text-white">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8 border-b border-[#1a1a1a] pb-6">
          <div className="flex items-center gap-4 text-xs mono uppercase tracking-widest opacity-60 mb-2">
            <span className="bg-[#1a1a1a] text-white px-2 py-0.5">Admin Module</span>
            <span>RAG Ingestion Center</span>
          </div>
          <h1 className="text-4xl font-bold tracking-tight uppercase italic serif mt-4">Knowledge Base</h1>
          <p className="mt-4 text-sm opacity-80 font-mono">
            &gt; Manually establish strict action approval boundaries by uploading policy PDFs.<br/>
            &gt; Agent will autonomously scrape these vector geometries during intent routing.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2">
            <div 
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`border-2 border-dashed transition-all duration-200 bg-white p-16 flex flex-col items-center justify-center text-center cursor-pointer
                ${isDragging ? 'border-[#1a1a1a] bg-gray-50/50' : 'border-[#e5e5e5] hover:border-[#1a1a1a]'}`}
            >
              <div className="bg-[#f9f9f7] p-4 mb-4 border border-[#1a1a1a]">
                <UploadCloud className="w-8 h-8 opacity-80" />
              </div>
              <h3 className="text-lg font-bold serif italic mb-2">Drag & Drop Documents</h3>
              <p className="text-sm opacity-60 font-mono max-w-sm">
                Drop PDF standard operating procedures or Markdown rule files here to initiate embedding pipeline to Pinecone Vector DB.
              </p>
            </div>
          </div>

          <div className="border border-[#1a1a1a] bg-white relative">
            <div className="absolute top-0 right-0 bg-[#1a1a1a] text-white mono font-bold text-[9px] px-2 py-0.5">
              SYNC_STATUS
            </div>
            <div className="p-4 border-b border-[#1a1a1a] bg-[#f9f9f7]">
              <h3 className="font-bold flex items-center gap-2 serif italic">
                <Database className="w-4 h-4" /> Integration Log
              </h3>
            </div>
            
            <div className="p-4 h-64 overflow-y-auto font-mono text-xs space-y-3">
              {files.length === 0 ? (
                <div className="opacity-40 italic text-center text-sm pt-8">No current uploads...</div>
              ) : (
                files.map((f, i) => (
                  <div key={i} className="flex items-start justify-between border-b border-gray-100 pb-2">
                    <div className="flex items-center gap-2 truncate pr-4">
                      <FileText className="w-3 h-3 opacity-60 flex-shrink-0" />
                      <span className="truncate">{f.name}</span>
                    </div>
                    {f.status === 'uploading' && <span className="text-blue-600 uppercase text-[10px] whitespace-nowrap">Ingesting...</span>}
                    {f.status === 'success' && <CheckCircle className="w-4 h-4 text-green-600 flex-shrink-0" />}
                    {f.status === 'error' && <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
