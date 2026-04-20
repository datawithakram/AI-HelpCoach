'use client';

import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { 
  Upload, 
  Play, 
  FileJson, 
  FileSpreadsheet, 
  Activity, 
  CheckCircle, 
  AlertCircle, 
  Loader2,
  Video,
  Download,
  Search,
  Settings
} from 'lucide-react';
import { cn } from '@/lib/utils';

const API_BASE = 'http://localhost:8000';

interface TaskStatus {
  task_id: string;
  status: 'PENDING' | 'PROGRESS' | 'SUCCESS' | 'FAILURE';
  result?: {
    output_video: string;
    output_data: string;
    status: string;
  };
  meta?: {
    status: string;
  };
}

export default function SoccerSaaS() {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [currentTaskId, setCurrentTaskId] = useState<string | null>(null);
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null);
  const [polling, setPolling] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Poll status every 2 seconds if a task is active
  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (currentTaskId && polling) {
      interval = setInterval(async () => {
        try {
          const res = await axios.get<TaskStatus>(`${API_BASE}/status/${currentTaskId}`);
          setTaskStatus(res.data);
          
          if (res.data.status === 'SUCCESS' || res.data.status === 'FAILURE') {
            setPolling(false);
          }
        } catch (err) {
          console.error("Polling error:", err);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [currentTaskId, polling]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await axios.post(`${API_BASE}/upload`, formData);
      setCurrentTaskId(res.data.task_id);
      setPolling(true);
      setTaskStatus({ task_id: res.data.task_id, status: 'PENDING' });
    } catch (err) {
      console.error("Upload error:", err);
      alert("Upload failed. Ensure the FastAPI server is running on localhost:8000.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0c] text-slate-200 selection:bg-emerald-500/30 font-sans">
      {/* Background Glow */}
      <div className="fixed top-0 left-0 w-full h-full pointer-events-none z-0">
        <div className="absolute top-[-10%] left-[-5%] w-[40%] h-[40%] bg-emerald-600/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[-5%] w-[40%] h-[40%] bg-blue-600/10 blur-[120px] rounded-full" />
      </div>

      {/* Nav */}
      <header className="sticky top-0 z-50 border-b border-white/5 bg-[#0a0a0c]/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-emerald-400 to-blue-500 rounded-lg flex items-center justify-center">
              <Activity className="w-5 h-5 text-black font-bold" />
            </div>
            <span className="font-bold text-xl tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white to-slate-400">
              PitchSense <span className="text-emerald-400">AI</span>
            </span>
          </div>
          <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-400">
            <a href="#" className="hover:text-white transition-colors">Dashboard</a>
            <a href="#" className="hover:text-white transition-colors">Analytics</a>
            <a href="#" className="hover:text-white transition-colors">Models</a>
          </nav>
          <div className="flex items-center gap-4">
            <button className="p-2 hover:bg-white/5 rounded-full transition-colors"><Settings className="w-5 h-5" /></button>
            <div className="w-8 h-8 rounded-full bg-slate-800 border border-white/10" />
          </div>
        </div>
      </header>

      <main className="relative z-10 max-w-7xl mx-auto px-6 py-12">
        <div className="flex flex-col gap-12">
          
          {/* Hero / Upload Section */}
          <section className="grid lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-6">
              <h1 className="text-5xl md:text-6xl font-bold leading-[1.1] tracking-tight text-white">
                Next-Gen <br />
                <span className="text-emerald-400">Football Analytics</span>
              </h1>
              <p className="text-lg text-slate-400 max-w-lg leading-relaxed">
                Transform raw footage into actionable insights. Automate player tracking, ball detection, 
                and team clustering with our production-grade SaaS infrastructure.
              </p>
              <div className="flex flex-wrap gap-4 pt-4">
                <div className="flex items-center gap-2 px-3 py-1.5 bg-white/5 border border-white/10 rounded-full text-xs font-medium">
                  <CheckCircle className="w-3 h-3 text-emerald-400" /> YOLOv8 Native
                </div>
                <div className="flex items-center gap-2 px-3 py-1.5 bg-white/5 border border-white/10 rounded-full text-xs font-medium">
                  <CheckCircle className="w-3 h-3 text-emerald-400" /> SigLIP Clustering
                </div>
                <div className="flex items-center gap-2 px-3 py-1.5 bg-white/5 border border-white/10 rounded-full text-xs font-medium">
                  <CheckCircle className="w-3 h-3 text-emerald-400" /> Real-time Radar
                </div>
              </div>
            </div>

            <div className="relative group">
              <div className="absolute -inset-0.5 bg-gradient-to-r from-emerald-500 to-blue-600 rounded-3xl blur opacity-25 group-hover:opacity-40 transition duration-1000"></div>
              <div className="relative bg-[#111114] border border-white/10 rounded-3xl p-8 shadow-2xl">
                {!currentTaskId ? (
                  <div 
                    className={cn(
                      "flex flex-col items-center justify-center border-2 border-dashed border-white/10 rounded-2xl py-12 px-4 transition-all hover:border-emerald-500/50 hover:bg-emerald-500/5",
                      file ? "bg-emerald-500/5 border-emerald-500/30" : ""
                    )}
                    onClick={() => fileInputRef.current?.click()}
                  >
                    <input 
                      type="file" 
                      ref={fileInputRef} 
                      className="hidden" 
                      onChange={handleFileChange} 
                      accept="video/*,image/*" 
                    />
                    <div className="w-16 h-16 bg-emerald-500/10 rounded-2xl flex items-center justify-center mb-6">
                      <Upload className="w-8 h-8 text-emerald-400" />
                    </div>
                    <h3 className="text-lg font-semibold text-white mb-2">
                      {file ? file.name : "Upload Media File"}
                    </h3>
                    <p className="text-slate-500 text-sm text-center max-w-[240px]">
                      Drag and drop your match video or image here. Supported: .mp4, .jpg, .png
                    </p>
                    {file && !uploading && (
                      <button 
                        onClick={(e) => {
                          e.stopPropagation();
                          handleUpload();
                        }}
                        className="mt-8 px-8 py-3 bg-emerald-500 hover:bg-emerald-600 text-black font-bold rounded-xl transition-all shadow-lg shadow-emerald-500/20"
                      >
                        Start AI Analysis
                      </button>
                    )}
                    {uploading && (
                      <button disabled className="mt-8 px-8 py-3 bg-slate-800 text-slate-400 font-bold rounded-xl flex items-center gap-2">
                        <Loader2 className="w-4 h-4 animate-spin" /> Uploading...
                      </button>
                    )}
                  </div>
                ) : (
                  <div className="py-6 flex flex-col items-center text-center">
                    <div className={cn(
                      "w-16 h-16 rounded-2xl flex items-center justify-center mb-6",
                      taskStatus?.status === 'SUCCESS' ? "bg-emerald-500/10 text-emerald-400" :
                      taskStatus?.status === 'FAILURE' ? "bg-red-500/10 text-red-400" :
                      "bg-blue-500/10 text-blue-400 animate-pulse"
                    )}>
                      {taskStatus?.status === 'SUCCESS' ? <CheckCircle className="w-8 h-8" /> : 
                       taskStatus?.status === 'FAILURE' ? <AlertCircle className="w-8 h-8" /> : 
                       <Loader2 className="w-8 h-8 animate-spin" />}
                    </div>
                    <h3 className="text-xl font-bold text-white mb-2">
                      {taskStatus?.status === 'SUCCESS' ? "Processing Complete" : 
                       taskStatus?.status === 'FAILURE' ? "Analysis Failed" : 
                       "AI Analyzing Content..."}
                    </h3>
                    <p className="text-slate-400 text-sm mb-8">
                      {taskStatus?.status === 'PROGRESS' ? taskStatus.meta?.status : 
                       taskStatus?.status === 'SUCCESS' ? "All data has been scraped and video is ready." :
                       "Check the backend logs for more details."}
                    </p>
                    
                    {taskStatus?.status === 'SUCCESS' && (
                      <div className="grid grid-cols-2 gap-3 w-full">
                        <a 
                          href={`${API_BASE}/download/${currentTaskId}/video`}
                          target="_blank"
                          className="flex items-center justify-center gap-2 px-4 py-3 bg-white/5 border border-white/10 rounded-xl hover:bg-white/10 transition-colors"
                        >
                          <Video className="w-4 h-4" /> Watch Video
                        </a>
                        <a 
                          href={`${API_BASE}/download/${currentTaskId}/json`}
                          className="flex items-center justify-center gap-2 px-4 py-3 bg-white/5 border border-white/10 rounded-xl hover:bg-white/10 transition-colors"
                        >
                          <FileJson className="w-4 h-4" /> Export JSON
                        </a>
                      </div>
                    )}

                    <button 
                      onClick={() => { setCurrentTaskId(null); setFile(null); }}
                      className="mt-6 text-sm text-slate-500 hover:text-white transition-colors underline underline-offset-4"
                    >
                      Process Another File
                    </button>
                  </div>
                )}
              </div>
            </div>
          </section>

          {/* Results Display */}
          {taskStatus?.status === 'SUCCESS' && taskStatus.result && (
            <section className="space-y-6">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-white flex items-center gap-3">
                  <Play className="w-6 h-6 text-emerald-400" /> Scraped Analysis Output
                </h2>
                <div className="flex items-center gap-3">
                  <button className="flex items-center gap-2 px-4 py-2 bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 rounded-lg text-sm font-semibold">
                    <Download className="w-4 h-4" /> Download All Results
                  </button>
                </div>
              </div>

              <div className="grid lg:grid-cols-3 gap-8">
                <div className="lg:col-span-2 bg-[#111114] border border-white/10 rounded-3xl overflow-hidden shadow-2xl aspect-video relative group">
                  <video 
                    controls 
                    className="w-full h-full object-contain"
                    src={`${API_BASE}/download/${currentTaskId}/video`}
                  />
                </div>
                <div className="flex flex-col gap-6">
                  <div className="bg-[#111114] border border-white/10 rounded-3xl p-6 flex-1">
                    <h3 className="text-sm font-bold uppercase tracking-widest text-slate-500 mb-6">Data Feeds</h3>
                    <div className="space-y-4">
                      <DataCard 
                        icon={<FileJson className="w-5 h-5" />} 
                        label="Structured Tracking Data" 
                        format="JSON" 
                        url={`${API_BASE}/download/${currentTaskId}/json`}
                      />
                      <DataCard 
                        icon={<FileSpreadsheet className="w-5 h-5" />} 
                        label="Analytics Summary" 
                        format="CSV" 
                        url={`${API_BASE}/download/${currentTaskId}/csv`}
                      />
                    </div>
                  </div>
                  <div className="bg-emerald-500/5 border border-emerald-500/10 rounded-3xl p-6">
                    <h3 className="text-sm font-bold uppercase tracking-widest text-emerald-500/50 mb-4">Processing Stats</h3>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-xs text-slate-500 uppercase tracking-tighter">Device</p>
                        <p className="font-bold text-white">CPU / CUDA</p>
                      </div>
                      <div>
                        <p className="text-xs text-slate-500 uppercase tracking-tighter">Model</p>
                        <p className="font-bold text-white">YOLOv8l</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </section>
          )}

        </div>
      </main>

      <footer className="mt-24 border-t border-white/5 py-12">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row justify-between items-center gap-8">
          <p className="text-slate-500 text-sm">© 2026 PitchSense AI Analytics. Built for SaaS performance.</p>
          <div className="flex items-center gap-6">
            <a href="#" className="text-slate-500 hover:text-white transition-colors text-sm">Terms</a>
            <a href="#" className="text-slate-500 hover:text-white transition-colors text-sm">Privacy</a>
            <a href="#" className="text-slate-500 hover:text-white transition-colors text-sm">GitHub</a>
          </div>
        </div>
      </footer>
    </div>
  );
}

function DataCard({ icon, label, format, url }: { icon: React.ReactNode, label: string, format: string, url: string }) {
  return (
    <div className="group p-4 bg-white/5 border border-white/10 rounded-2xl flex items-center justify-between hover:bg-white/[0.08] transition-all cursor-default">
      <div className="flex items-center gap-4">
        <div className="w-10 h-10 bg-white/5 rounded-xl flex items-center justify-center text-slate-400 group-hover:text-emerald-400 transition-colors">
          {icon}
        </div>
        <div>
          <h4 className="text-sm font-semibold text-white">{label}</h4>
          <span className="text-xs font-mono text-slate-500">{format} Output</span>
        </div>
      </div>
      <a 
        href={url} 
        download 
        className="w-8 h-8 bg-white/5 rounded-lg flex items-center justify-center text-slate-500 hover:bg-emerald-500 hover:text-black transition-all"
      >
        <Download className="w-4 h-4" />
      </a>
    </div>
  );
}
