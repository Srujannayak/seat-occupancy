import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import {
    Camera,
    Upload,
    RotateCcw,
    Armchair,
    Clock,
    AlertCircle,
    Download,
    Film
} from 'lucide-react';

const API_URL = "http://localhost:8000/api";

const LiveDashboard = ({ user }) => {
    const [seats, setSeats] = useState([]);
    const [isUploading, setIsUploading] = useState(false);
    const [uploadProgress, setUploadProgress] = useState("");
    const videoRef = useRef(null);

    const [processingComplete, setProcessingComplete] = useState(false);
    const [progress, setProgress] = useState(0);

    const handleDownloadRecording = () => {
        window.open(`${API_URL}/download_recording`, '_blank');
    };

    // Poll for seat status and processing status
    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const [seatsRes, statusRes] = await Promise.all([
                    axios.get(`${API_URL}/seats`),
                    axios.get(`${API_URL}/status`)
                ]);
                setSeats(seatsRes.data);
                if (statusRes.data.progress !== undefined) {
                    setProgress(statusRes.data.progress);
                }
                if (statusRes.data.processing_complete) {
                    setProcessingComplete(true);
                } else {
                    setProcessingComplete(false);
                }
            } catch (err) {
                console.error("Polling error:", err);
            }
        }, 1000);
        return () => clearInterval(interval);
    }, []);

    const handleDownloadReport = () => {
        window.open(`${API_URL}/download_csv`, '_blank');
    };

    const handleFileUpload = async (event) => {
        const file = event.target.files[0];
        if (!file) return;

        setIsUploading(true);
        setUploadProgress("Uploading...");
        setProcessingComplete(false); // Reset status on new upload
        const formData = new FormData();
        formData.append("file", file);

        try {
            const uploadUrl = user ? `${API_URL}/upload_video?user_id=${user.user_id}` : `${API_URL}/upload_video`;
            await axios.post(uploadUrl, formData);
            setUploadProgress("Processing started!");
            setTimeout(() => {
                setIsUploading(false);
                setUploadProgress("");
            }, 3000);
        } catch (err) {
            console.error("Upload error:", err);
            setUploadProgress("Upload failed.");
            setTimeout(() => setIsUploading(false), 3000);
        }
    };

    const handleResetLive = async () => {
        try {
            setProcessingComplete(false);
            await axios.post(`${API_URL}/reset_live`);
        } catch (err) {
            console.error("Reset error:", err);
        }
    };



    return (
        <div className="container">
            <header style={{ marginBottom: '2rem' }}>
                <h1 className="text-gradient" style={{ fontSize: '2.5rem' }}>Live Occupancy Dashboard</h1>
                <p style={{ color: 'var(--text-muted)' }}>Real-time seat monitoring and AI detection</p>
            </header>


            <div className="dashboard-grid">
                {/* Left: Video Feed */}
                <section className="glass-panel" style={{ padding: '1rem', overflow: 'hidden' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', padding: '0.5rem' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <div className="status-badge status-available" style={{ width: '8px', height: '8px', padding: 0 }}></div>
                            <span style={{ fontWeight: '600' }}>Live Stream</span>
                        </div>
                        <div style={{ display: 'flex', gap: '0.75rem' }}>
                            <button className="btn btn-outline" onClick={handleResetLive}>
                                <RotateCcw size={18} /> Reset Live
                            </button>
                            <label className="btn btn-primary">
                                <Upload size={18} /> {isUploading ? uploadProgress : "Upload Video"}
                                <input type="file" hidden onChange={handleFileUpload} accept="video/*" />
                            </label>
                        </div>
                    </div>

                    <div style={{ position: 'relative', background: '#000', borderRadius: '1rem', overflow: 'hidden', aspectRatio: '16/9' }}>
                        {processingComplete ? (
                            <div style={{
                                position: 'absolute', inset: 0,
                                display: 'flex', flexDirection: 'column',
                                alignItems: 'center', justifyContent: 'center',
                                background: 'rgba(0,0,0,0.8)', color: 'white'
                            }}>
                                <h2 style={{ marginBottom: '0.5rem' }}>✅ Processing Complete</h2>
                                <p style={{ color: 'rgba(255,255,255,0.6)', fontSize: '0.9rem', marginBottom: '1.5rem' }}>Your video has been processed. Download the results below.</p>
                                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', justifyContent: 'center' }}>
                                    <button className="btn btn-primary" onClick={handleDownloadRecording} style={{ gap: '0.5rem' }}>
                                        <Film size={20} /> Download Recording
                                    </button>
                                    <button className="btn btn-outline" onClick={handleDownloadReport} style={{ gap: '0.5rem' }}>
                                        <Download size={20} /> Download CSV Report
                                    </button>
                                </div>
                            </div>
                        ) : (
                            <img
                                src={`${API_URL}/video_feed`}
                                alt="Live Detection Stream"
                                style={{ width: '100%', height: '100%', objectFit: 'contain' }}
                                onError={(e) => {
                                    e.target.src = "https://via.placeholder.com/640x480?text=Waiting+for+Video+Source...";
                                }}
                            />
                        )}
                    </div>

                    {!processingComplete && progress > 0 && (
                        <div style={{ marginTop: '1rem' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.85rem' }}>
                                <span style={{ color: 'var(--text-muted)' }}>AI Processing Progress</span>
                                <span style={{ color: 'var(--primary)', fontWeight: '600' }}>{progress}%</span>
                            </div>
                            <div style={{ height: '6px', background: 'rgba(255,255,255,0.05)', borderRadius: '3px', overflow: 'hidden' }}>
                                <div style={{
                                    width: `${progress}%`,
                                    height: '100%',
                                    background: 'linear-gradient(90deg, var(--primary), #8b5cf6)',
                                    transition: 'width 0.3s ease'
                                }}></div>
                            </div>
                        </div>
                    )}
                </section>

                {/* Right: Seat Status List */}
                <section className="glass-panel" style={{ padding: '1.5rem' }}>
                    <div style={{ marginBottom: '1.5rem' }}>
                        <h2 style={{ fontSize: '1.25rem' }}>Seat Inventory</h2>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '500px', overflowY: 'auto', paddingRight: '0.5rem' }}>
                        {seats.map((seat) => (
                            <div key={seat.seat_id} className="glass-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                                    <div style={{
                                        padding: '0.5rem',
                                        borderRadius: '0.75rem',
                                        background: seat.status === 'OCCUPIED' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)'
                                    }}>
                                        <Armchair size={20} color={seat.status === 'OCCUPIED' ? '#ef4444' : '#10b981'} />
                                    </div>
                                    <div>
                                        <div style={{ fontWeight: '600' }}>{seat.seat_id}</div>
                                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                                            <Clock size={12} /> {seat.duration}s session
                                        </div>
                                    </div>
                                </div>
                                <div className={`status-badge ${seat.status === 'OCCUPIED' ? 'status-occupied' :
                                    seat.status === 'VERIFYING' ? 'status-verifying' : 'status-available'
                                    }`}>
                                    {seat.status}
                                </div>
                            </div>
                        ))}
                        {seats.length === 0 && (
                            <div style={{ textAlign: 'center', padding: '3rem 1rem', color: 'var(--text-muted)' }}>
                                <AlertCircle size={40} style={{ marginBottom: '1rem', opacity: 0.5 }} />
                                <p>No seats detected yet.</p>
                                <p style={{ fontSize: '0.8rem' }}>AI is scanning the environment...</p>
                            </div>
                        )}
                    </div>
                </section>
            </div>
        </div>
    );
};

export default LiveDashboard;
