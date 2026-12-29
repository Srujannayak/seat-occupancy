import React, { useState } from 'react';
import axios from 'axios';
import { Monitor } from 'lucide-react';

const API_URL = "http://localhost:8000/api";

const Login = ({ onLogin }) => {
    const [isLogin, setIsLogin] = useState(true);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            const endpoint = isLogin ? '/login' : '/register';
            const res = await axios.post(`${API_URL}${endpoint}`, { username, password });
            if (res.data && res.data.user_id) {
                onLogin(res.data);
            }
        } catch (err) {
            setError(err.response?.data?.detail || 'Authentication failed');
        }
    };

    return (
        <div className="container" style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
            <div className="glass-card" style={{ width: '400px', textAlign: 'center' }}>
                <Monitor size={48} color="var(--primary)" style={{ margin: '0 auto 1rem auto' }} />
                <h2 style={{ marginBottom: '1.5rem' }}>{isLogin ? 'Welcome Back' : 'Create Account'}</h2>
                <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                    <input 
                        type="text" 
                        placeholder="Username" 
                        value={username} 
                        onChange={e => setUsername(e.target.value)} 
                        required 
                        style={{ padding: '0.75rem', borderRadius: '0.5rem', border: '1px solid var(--glass-border)', background: 'rgba(0,0,0,0.5)', color: 'white' }}
                    />
                    <input 
                        type="password" 
                        placeholder="Password" 
                        value={password} 
                        onChange={e => setPassword(e.target.value)} 
                        required 
                        style={{ padding: '0.75rem', borderRadius: '0.5rem', border: '1px solid var(--glass-border)', background: 'rgba(0,0,0,0.5)', color: 'white' }}
                    />
                    {error && <div style={{ color: 'var(--danger)', fontSize: '0.9rem' }}>{error}</div>}
                    <button type="submit" className="btn btn-primary" style={{ justifyContent: 'center', width: '100%' }}>
                        {isLogin ? 'Login' : 'Register'}
                    </button>
                </form>
                <div style={{ marginTop: '1.5rem', fontSize: '0.9rem', color: 'var(--text-muted)', cursor: 'pointer' }} onClick={() => setIsLogin(!isLogin)}>
                    <span style={{ textDecoration: 'underline' }}>{isLogin ? "Don't have an account? Register" : "Already have an account? Login"}</span>
                </div>
            </div>
        </div>
    );
};

export default Login;
