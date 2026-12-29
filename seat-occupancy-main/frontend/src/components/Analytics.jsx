import React, { useEffect, useState } from 'react';
import axios from 'axios';
import {
    BarChart,
    Bar,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer,
    Cell
} from 'recharts';
import {
    TrendingUp,
    History,
    Calendar,
    Clock,
    LayoutDashboard
} from 'lucide-react';

const API_URL = "http://localhost:8000/api";

const Analytics = ({ user }) => {
    const [data, setData] = useState({
        total_seats: 0,
        occupied_count: 0,
        seat_stats: [],
        recent_activity: [],
        video_id: ''
    });
    const [workspaces, setWorkspaces] = useState([]);
    const [selectedWorkspace, setSelectedWorkspace] = useState('');

    const fetchData = async (workspaceId = '') => {
        try {
            const url = workspaceId
                ? `${API_URL}/analytics?workspace_id=${workspaceId}`
                : `${API_URL}/analytics`;
            const res = await axios.get(url);
            setData(res.data);
        } catch (e) {
            console.error("Analytics fetch error:", e);
        }
    };

    const fetchWorkspaces = async () => {
        try {
            const url = user ? `${API_URL}/workspaces?user_id=${user.user_id}` : `${API_URL}/workspaces`;
            const res = await axios.get(url);
            setWorkspaces(res.data);
            if (res.data.length > 0 && !selectedWorkspace) {
                // Default to current if not set, but the API handles the "current" if no ID passed
            }
        } catch (e) {
            console.error("Workspaces fetch error:", e);
        }
    };

    useEffect(() => {
        fetchWorkspaces();
        fetchData();

        // Polling for live updates if it's the current workspace
        const interval = setInterval(() => {
            if (!selectedWorkspace) fetchData();
        }, 5000);

        return () => clearInterval(interval);
    }, []);

    const handleWorkspaceChange = (e) => {
        const wsId = e.target.value;
        setSelectedWorkspace(wsId);
        fetchData(wsId);
    };

    const handleDeleteWorkspace = async () => {
        if (!selectedWorkspace) {
            alert("Cannot delete the current active session.");
            return;
        }
        if (window.confirm(`Are you sure you want to delete ${workspaces.find(w => w.id == selectedWorkspace)?.name}?`)) {
            try {
                await axios.delete(`${API_URL}/workspaces/${selectedWorkspace}`);
                setSelectedWorkspace('');
                fetchWorkspaces();
                fetchData();
            } catch (e) {
                console.error("Delete error:", e);
                alert("Failed to delete workspace.");
            }
        }
    };

    const handleClearAll = async () => {
        if (window.confirm("CRITICAL: This will PERMANENTLY delete ALL historical data and workspaces. Proceed?")) {
            try {
                await axios.delete(`${API_URL}/workspaces`);
                setSelectedWorkspace('');
                fetchWorkspaces();
                fetchData();
            } catch (e) {
                console.error("Clear all error:", e);
                alert("Failed to clear data.");
            }
        }
    };

    if (!data) return (
        <div className="container" style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
            <div className="text-gradient" style={{ fontSize: '1.5rem', fontWeight: '600' }}>Loading Analytics...</div>
        </div>
    );

    const COLORS = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444'];

    return (
        <div className="container">
            <header style={{
                marginBottom: '2.5rem',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '1rem'
            }}>
                <div>
                    <h1 className="text-gradient" style={{ fontSize: '2.5rem', marginBottom: '0.5rem' }}>Occupancy Analytics</h1>
                    <p style={{ color: 'var(--text-muted)' }}>
                        Data for: <span style={{ color: 'var(--text-primary)', fontWeight: '600' }}>
                            {selectedWorkspace
                                ? workspaces.find(w => w.id == selectedWorkspace)?.name
                                : (data.workspace || 'Current Session')}
                        </span>
                    </p>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                    <label style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>Workspace:</label>
                    <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
                        <select
                            value={selectedWorkspace}
                            onChange={handleWorkspaceChange}
                            style={{
                                background: 'rgba(255, 255, 255, 0.05)',
                                border: '1px solid rgba(255, 255, 255, 0.1)',
                                borderRadius: '8px',
                                color: 'var(--text-primary)',
                                padding: '0.5rem 1rem',
                                outline: 'none',
                                cursor: 'pointer',
                                minWidth: '180px'
                            }}
                        >
                            <option value="">Current Session</option>
                            {workspaces.map(ws => (
                                <option key={ws.id} value={ws.id}>{ws.name}</option>
                            ))}
                        </select>

                        {selectedWorkspace && (
                            <button
                                onClick={handleDeleteWorkspace}
                                className="btn btn-outline"
                                style={{
                                    padding: '0.5rem 0.75rem',
                                    borderColor: 'rgba(239, 68, 68, 0.3)',
                                    color: '#ef4444',
                                    gap: '0.5rem'
                                }}
                            >
                                Clear This
                            </button>
                        )}

                        <button
                            onClick={handleClearAll}
                            className="btn btn-outline"
                            style={{
                                padding: '0.5rem 0.75rem',
                                borderColor: 'rgba(255, 255, 255, 0.1)',
                                color: 'var(--text-muted)'
                            }}
                        >
                            Clear All Data
                        </button>
                    </div>
                </div>
            </header>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem', marginBottom: '3rem' }}>
                {/* Chart Section */}
                <div className="glass-panel" style={{ padding: '2rem', minHeight: '400px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
                        <TrendingUp className="text-primary" size={24} />
                        <h2 style={{ fontSize: '1.25rem' }}>Seat Utilization (Minutes)</h2>
                    </div>
                    <div style={{ width: '100%', height: '300px' }}>
                        <ResponsiveContainer>
                            <BarChart data={data.seat_stats}>
                                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                                <XAxis
                                    dataKey="seat_id"
                                    stroke="#94a3b8"
                                    fontSize={12}
                                    tickLine={false}
                                    axisLine={false}
                                />
                                <YAxis
                                    stroke="#94a3b8"
                                    fontSize={12}
                                    tickLine={false}
                                    axisLine={false}
                                />
                                <Tooltip
                                    contentStyle={{
                                        background: 'rgba(15, 23, 42, 0.9)',
                                        border: '1px solid rgba(255,255,255,0.1)',
                                        borderRadius: '0.75rem',
                                        backdropFilter: 'blur(10px)'
                                    }}
                                    itemStyle={{ color: '#fff' }}
                                />
                                <Bar dataKey="total_minutes" radius={[6, 6, 0, 0]}>
                                    {data.seat_stats.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                    ))}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Summary Table */}
                <div className="glass-panel" style={{ padding: '2rem' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '2rem' }}>
                        <History className="text-secondary" size={24} />
                        <h2 style={{ fontSize: '1.25rem' }}>Recent Activity</h2>
                    </div>
                    <div style={{ overflowY: 'auto', maxHeight: '310px' }}>
                        <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: '0 0.75rem' }}>
                            <thead>
                                <tr style={{ color: 'var(--text-muted)', fontSize: '0.85rem', textAlign: 'left' }}>
                                    <th style={{ padding: '0 0.75rem' }}>Time</th>
                                    <th style={{ padding: '0 0.75rem' }}>Seat</th>
                                    <th style={{ padding: '0 0.75rem' }}>Duration</th>
                                    <th style={{ padding: '0 0.75rem' }}>Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {data.recent_activity.map((log, index) => (
                                    <tr key={index} className="glass-card" style={{ display: 'table-row', border: 'none' }}>
                                        <td style={{ padding: '0.75rem', borderRadius: '0.75rem 0 0 0.75rem' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                <Calendar size={14} className="text-muted" /> {log.time}
                                            </div>
                                        </td>
                                        <td style={{ padding: '0.75rem', fontWeight: '600' }}>{log.seat_id}</td>
                                        <td style={{ padding: '0.75rem' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                                <Clock size={14} /> {log.duration} min
                                            </div>
                                        </td>
                                        <td style={{ padding: '0.75rem', borderRadius: '0 0.75rem 0.75rem 0' }}>
                                            <span className={`status-badge ${log.status === 'Completed' ? 'status-available' : 'status-verifying'}`}>
                                                {log.status}
                                            </span>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                        {data.recent_activity.length === 0 && (
                            <div style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                                No activity records found.
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Analytics;
