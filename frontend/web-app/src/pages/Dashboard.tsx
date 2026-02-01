import React from 'react';
import { useNavigate } from 'react-router-dom';

interface User {
  id: number;
  telegram_id: string;
  username: string;
  first_name: string;
  balance: number;
  bonus_balance: number;
  vip_level: string;
}

interface Props {
  user: User;
}

const Dashboard: React.FC<Props> = ({ user }) => {
  const navigate = useNavigate();

  const games = [
    {
      id: 'aviator',
      name: 'Aviator',
      icon: '✈️',
      description: 'Real-time multiplier game',
      path: '/aviator',
      color: 'from-blue-600 to-blue-800',
    },
    {
      id: 'apple-fortune',
      name: 'Apple Fortune',
      icon: '🍎',
      description: 'Spin the lucky slots',
      path: '/apple-fortune',
      color: 'from-red-600 to-red-800',
    },
    {
      id: 'mines',
      name: 'Mines',
      icon: '💣',
      description: 'Strategic bomb game',
      path: '/mines',
      color: 'from-yellow-600 to-yellow-800',
    },
  ];

  const vipBenefits: Record<string, string> = {
    bronze: '1% Cashback',
    silver: '2% Cashback + Daily Bonus',
    gold: '3% Cashback + Personal Manager',
    diamond: '5% Cashback + VIP Support',
  };

  return (
    <div className="min-h-screen pb-20">
      {/* Header */}
      <div className="bg-gradient-to-r from-[#1a1a2e] to-[#16213e] border-b border-[#0f3460] p-6">
        <div className="max-w-6xl mx-auto">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-2xl font-bold text-white">
                Welcome, {user.first_name}! 👋
              </h1>
              <p className="text-gray-400 text-sm">@{user.username || 'Player'}</p>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={() => navigate('/profile')}
                className="p-2 bg-[#0f3460] rounded-lg hover:bg-[#16213e] transition"
              >
                <span className="text-2xl">👤</span>
              </button>
              <button
                onClick={() => navigate('/wallet')}
                className="p-2 bg-[#0f3460] rounded-lg hover:bg-[#16213e] transition"
              >
                <span className="text-2xl">💰</span>
              </button>
            </div>
          </div>

          {/* Balance Cards */}
          <div className="grid grid-cols-2 gap-4">
            <div className="bg-[#0f3460] rounded-lg p-4">
              <p className="text-gray-400 text-sm mb-1">Main Balance</p>
              <p className="text-2xl font-bold text-white">
                {user.balance.toLocaleString()} UZS
              </p>
            </div>
            <div className="bg-[#0f3460] rounded-lg p-4">
              <p className="text-gray-400 text-sm mb-1">Bonus Balance</p>
              <p className="text-2xl font-bold text-[#00ff88]">
                {user.bonus_balance.toLocaleString()} UZS
              </p>
            </div>
          </div>

          {/* VIP Status */}
          <div className="mt-4 bg-gradient-to-r from-yellow-600 to-orange-600 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-white/80">VIP Status</p>
                <p className="text-xl font-bold text-white uppercase">
                  👑 {user.vip_level}
                </p>
              </div>
              <div className="text-right">
                <p className="text-sm text-white/80">Benefits</p>
                <p className="text-sm font-semibold text-white">
                  {vipBenefits[user.vip_level] || 'N/A'}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Games Section */}
      <div className="max-w-6xl mx-auto p-6">
        <h2 className="text-2xl font-bold text-white mb-6">🎮 Games</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {games.map((game) => (
            <button
              key={game.id}
              onClick={() => navigate(game.path)}
              className="group relative overflow-hidden rounded-xl bg-gradient-to-br from-[#1a1a2e] to-[#0f3460] border border-[#0f3460] hover:border-[#00ff88] transition-all duration-300 transform hover:scale-105"
            >
              <div className="p-6">
                <div className="text-6xl mb-4 transform group-hover:scale-110 transition-transform">
                  {game.icon}
                </div>
                <h3 className="text-2xl font-bold text-white mb-2">{game.name}</h3>
                <p className="text-gray-400 text-sm mb-4">{game.description}</p>
                <div className="flex items-center justify-center gap-2 text-[#00ff88] font-semibold">
                  <span>Play Now</span>
                  <span className="transform group-hover:translate-x-1 transition-transform">
                    →
                  </span>
                </div>
              </div>
              
              {/* Animated gradient overlay */}
              <div className={`absolute inset-0 bg-gradient-to-br ${game.color} opacity-0 group-hover:opacity-20 transition-opacity`}></div>
            </button>
          ))}
        </div>

        {/* Quick Actions */}
        <div className="mt-8 grid grid-cols-2 md:grid-cols-4 gap-4">
          <button
            onClick={() => navigate('/wallet')}
            className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4 hover:bg-[#16213e] transition"
          >
            <div className="text-3xl mb-2">💳</div>
            <p className="text-white font-semibold">Deposit</p>
          </button>
          
          <button
            onClick={() => navigate('/wallet')}
            className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4 hover:bg-[#16213e] transition"
          >
            <div className="text-3xl mb-2">💸</div>
            <p className="text-white font-semibold">Withdraw</p>
          </button>
          
          <button
            onClick={() => navigate('/promotions')}
            className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4 hover:bg-[#16213e] transition"
          >
            <div className="text-3xl mb-2">🎁</div>
            <p className="text-white font-semibold">Promos</p>
          </button>
          
          <button
            onClick={() => navigate('/support')}
            className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4 hover:bg-[#16213e] transition"
          >
            <div className="text-3xl mb-2">💬</div>
            <p className="text-white font-semibold">Support</p>
          </button>
        </div>

        {/* Promo Banner */}
        <div className="mt-8 bg-gradient-to-r from-purple-600 to-pink-600 rounded-xl p-6 text-center">
          <h3 className="text-2xl font-bold text-white mb-2">
            🎉 Welcome Bonus Available!
          </h3>
          <p className="text-white/90 mb-4">
            Get 100% bonus on your first deposit
          </p>
          <button
            onClick={() => navigate('/promotions')}
            className="bg-white text-purple-600 px-6 py-2 rounded-lg font-bold hover:bg-gray-100 transition"
          >
            Claim Now
          </button>
        </div>

        {/* Footer */}
        <div className="mt-8 text-center text-gray-500 text-sm">
          <p>🎰 LuckyBet Casino - Play Responsibly</p>
          <p className="mt-2">18+ Only | Terms & Conditions Apply</p>
        </div>
      </div>

      {/* Bottom Navigation */}
      <div className="fixed bottom-0 left-0 right-0 bg-[#1a1a2e] border-t border-[#0f3460] p-4">
        <div className="max-w-6xl mx-auto flex items-center justify-around">
          <button
            onClick={() => navigate('/')}
            className="flex flex-col items-center gap-1 text-[#00ff88]"
          >
            <span className="text-2xl">🏠</span>
            <span className="text-xs font-semibold">Home</span>
          </button>
          
          <button
            onClick={() => navigate('/wallet')}
            className="flex flex-col items-center gap-1 text-gray-400 hover:text-white transition"
          >
            <span className="text-2xl">💰</span>
            <span className="text-xs font-semibold">Wallet</span>
          </button>
          
          <button
            onClick={() => navigate('/promotions')}
            className="flex flex-col items-center gap-1 text-gray-400 hover:text-white transition"
          >
            <span className="text-2xl">🎁</span>
            <span className="text-xs font-semibold">Promos</span>
          </button>
          
          <button
            onClick={() => navigate('/profile')}
            className="flex flex-col items-center gap-1 text-gray-400 hover:text-white transition"
          >
            <span className="text-2xl">👤</span>
            <span className="text-xs font-semibold">Profile</span>
          </button>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
