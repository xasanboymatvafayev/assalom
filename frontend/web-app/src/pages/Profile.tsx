import React from 'react';
import { useNavigate } from 'react-router-dom';

interface User {
  telegram_id: string;
  username: string;
  first_name: string;
  balance: number;
  bonus_balance: number;
  vip_level: string;
}

interface Props {
  user: User;
  setUser: React.Dispatch<React.SetStateAction<any>>;
}

const Profile: React.FC<Props> = ({ user }) => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e] pb-20">
      <div className="bg-[#1a1a2e] border-b border-[#0f3460] p-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <button onClick={() => navigate('/')} className="text-white">← Back</button>
          <h1 className="text-2xl font-bold text-white">👤 Profile</h1>
          <div className="w-20"></div>
        </div>
      </div>
      
      <div className="max-w-6xl mx-auto p-6">
        <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6 mb-4">
          <h3 className="text-xl font-bold text-white mb-4">User Information</h3>
          <div className="space-y-3">
            <div className="flex justify-between">
              <span className="text-gray-400">Name:</span>
              <span className="text-white font-semibold">{user.first_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Username:</span>
              <span className="text-white font-semibold">@{user.username}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">VIP Level:</span>
              <span className="text-[#00ff88] font-semibold uppercase">{user.vip_level}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Profile;
