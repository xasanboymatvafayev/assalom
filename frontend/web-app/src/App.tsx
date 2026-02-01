import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import axios from 'axios';
import { Toaster } from 'react-hot-toast';

// Pages
import Dashboard from './pages/Dashboard';
import AviatorGame from './pages/AviatorGame';
import AppleFortuneGame from './pages/AppleFortuneGame';
import MinesGame from './pages/MinesGame';
import Profile from './pages/Profile';
import Wallet from './pages/Wallet';
import Promotions from './pages/Promotions';
import Support from './pages/Support';

// Styles
import './App.css';

// API Configuration
const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';
axios.defaults.baseURL = API_URL;

interface User {
  id: number;
  telegram_id: string;
  username: string;
  first_name: string;
  balance: number;
  bonus_balance: number;
  vip_level: string;
  is_blacklisted: boolean;
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    // Get token from URL parameters (sent by Telegram bot)
    const params = new URLSearchParams(window.location.search);
    const urlToken = params.get('token');

    if (urlToken) {
      setToken(urlToken);
      localStorage.setItem('auth_token', urlToken);
      verifyToken(urlToken);
    } else {
      // Check localStorage
      const savedToken = localStorage.getItem('auth_token');
      if (savedToken) {
        setToken(savedToken);
        verifyToken(savedToken);
      } else {
        setLoading(false);
      }
    }
  }, []);

  const verifyToken = async (authToken: string) => {
    try {
      const response = await axios.post(
        '/api/auth/verify',
        {},
        {
          headers: {
            Authorization: `Bearer ${authToken}`,
          },
        }
      );

      if (response.data.success) {
        setUser(response.data.user);
        // Set default authorization header
        axios.defaults.headers.common['Authorization'] = `Bearer ${authToken}`;
      }
    } catch (error) {
      console.error('Token verification failed:', error);
      localStorage.removeItem('auth_token');
      setToken(null);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e] flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-t-4 border-b-4 border-[#00ff88] mx-auto mb-4"></div>
          <p className="text-white text-lg">Loading LuckyBet Casino...</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e] flex items-center justify-center px-4">
        <div className="text-center max-w-md">
          <div className="text-6xl mb-6">🎰</div>
          <h1 className="text-4xl font-bold text-white mb-4">LuckyBet Casino</h1>
          <p className="text-gray-400 mb-8">
            Please open this app through the Telegram bot to start playing.
          </p>
          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6">
            <p className="text-sm text-gray-500">
              Open your Telegram and send /start to @LuckyBet_Casino_Bot
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (user.is_blacklisted) {
    return (
      <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e] flex items-center justify-center px-4">
        <div className="text-center max-w-md">
          <div className="text-6xl mb-6">🚫</div>
          <h1 className="text-4xl font-bold text-red-500 mb-4">Account Blocked</h1>
          <p className="text-gray-400 mb-8">
            Your account has been blacklisted. Please contact support for more information.
          </p>
          <button className="bg-[#0f3460] text-white px-6 py-3 rounded-lg hover:bg-[#16213e] transition">
            Contact Support
          </button>
        </div>
      </div>
    );
  }

  return (
    <Router>
      <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e]">
        <Toaster
          position="top-center"
          toastOptions={{
            duration: 3000,
            style: {
              background: '#1a1a2e',
              color: '#fff',
              border: '1px solid #0f3460',
            },
            success: {
              iconTheme: {
                primary: '#00ff88',
                secondary: '#1a1a2e',
              },
            },
            error: {
              iconTheme: {
                primary: '#ff4757',
                secondary: '#1a1a2e',
              },
            },
          }}
        />

        <Routes>
          <Route path="/" element={<Dashboard user={user} />} />
          <Route path="/aviator" element={<AviatorGame user={user} />} />
          <Route path="/apple-fortune" element={<AppleFortuneGame user={user} />} />
          <Route path="/mines" element={<MinesGame user={user} />} />
          <Route path="/profile" element={<Profile user={user} setUser={setUser} />} />
          <Route path="/wallet" element={<Wallet user={user} setUser={setUser} />} />
          <Route path="/promotions" element={<Promotions user={user} />} />
          <Route path="/support" element={<Support user={user} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
