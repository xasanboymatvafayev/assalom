import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import toast from 'react-hot-toast';

interface User {
  balance: number;
  bonus_balance: number;
}

interface Props {
  user: User;
}

const AviatorGame: React.FC<Props> = ({ user }) => {
  const navigate = useNavigate();
  const [betAmount, setBetAmount] = useState<string>('1000');
  const [autoCashout, setAutoCashout] = useState<string>('2.00');
  const [currentMultiplier, setCurrentMultiplier] = useState<number>(1.0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [hasBet, setHasBet] = useState(false);
  const [crashed, setCrashed] = useState(false);
  const [crashPoint, setCrashPoint] = useState<number | null>(null);
  const [isFlying, setIsFlying] = useState(false);

  // Simulate game round
  useEffect(() => {
    if (isFlying && !crashed) {
      const interval = setInterval(() => {
        setCurrentMultiplier((prev) => {
          const newMultiplier = prev + 0.01;
          
          // Simulate crash (random between 1.5x and 10x for demo)
          if (crashPoint && newMultiplier >= crashPoint) {
            setCrashed(true);
            setIsFlying(false);
            if (hasBet) {
              toast.error(`💥 Crashed at ${crashPoint.toFixed(2)}x!`);
            }
            return crashPoint;
          }
          
          // Auto cashout
          if (hasBet && parseFloat(autoCashout) > 0 && newMultiplier >= parseFloat(autoCashout)) {
            handleCashout(newMultiplier);
          }
          
          return newMultiplier;
        });
      }, 100);

      return () => clearInterval(interval);
    }
  }, [isFlying, crashed, crashPoint, hasBet, autoCashout]);

  const startNewRound = async () => {
    try {
      const response = await axios.get('/api/games/aviator/current');
      if (response.data.success) {
        const crash = response.data.round.crash_point;
        setCrashPoint(crash);
        setCurrentMultiplier(1.0);
        setCrashed(false);
        setIsFlying(true);
        setHasBet(false);
      }
    } catch (error) {
      console.error('Failed to start round:', error);
      // Fallback: generate random crash point
      const randomCrash = 1 + Math.random() * 9; // 1.0 to 10.0
      setCrashPoint(randomCrash);
      setCurrentMultiplier(1.0);
      setCrashed(false);
      setIsFlying(true);
      setHasBet(false);
    }
  };

  const placeBet = async () => {
    const amount = parseFloat(betAmount);
    
    if (isNaN(amount) || amount <= 0) {
      toast.error('Invalid bet amount');
      return;
    }

    if (amount > user.balance + user.bonus_balance) {
      toast.error('Insufficient balance');
      return;
    }

    try {
      const response = await axios.post('/api/games/aviator/bet', {
        bet_amount: amount,
        auto_cashout: parseFloat(autoCashout) || null,
      });

      if (response.data.success) {
        setHasBet(true);
        toast.success(`Bet placed: ${amount.toLocaleString()} UZS`);
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to place bet');
    }
  };

  const handleCashout = async (multiplier?: number) => {
    if (!hasBet) return;

    const cashoutMultiplier = multiplier || currentMultiplier;

    try {
      const response = await axios.post('/api/games/aviator/cashout', {
        multiplier: cashoutMultiplier,
      });

      if (response.data.success) {
        const winAmount = response.data.win_amount;
        setHasBet(false);
        toast.success(`🎉 Won ${winAmount.toLocaleString()} UZS at ${cashoutMultiplier.toFixed(2)}x!`);
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Failed to cashout');
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e] pb-20">
      {/* Header */}
      <div className="bg-[#1a1a2e] border-b border-[#0f3460] p-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-2 text-white hover:text-[#00ff88] transition"
          >
            <span className="text-xl">←</span>
            <span className="font-semibold">Back</span>
          </button>
          <h1 className="text-2xl font-bold text-white">✈️ Aviator</h1>
          <div className="text-white">
            <p className="text-sm text-gray-400">Balance</p>
            <p className="font-bold">{(user.balance + user.bonus_balance).toLocaleString()} UZS</p>
          </div>
        </div>
      </div>

      <div className="max-w-6xl mx-auto p-6">
        {/* Game Display */}
        <div className="bg-gradient-to-br from-blue-900 to-purple-900 rounded-xl p-8 mb-6 relative overflow-hidden">
          <div className="text-center mb-8">
            {!isFlying && !crashed && (
              <div className="mb-4">
                <p className="text-white text-xl mb-4">Waiting for next round...</p>
                <button
                  onClick={startNewRound}
                  className="bg-[#00ff88] text-black px-8 py-3 rounded-lg font-bold hover:bg-[#00dd77] transition"
                >
                  Start Round
                </button>
              </div>
            )}

            {isFlying && !crashed && (
              <div className="animate-bounce">
                <div className="text-8xl mb-4">✈️</div>
                <div className="text-6xl font-bold text-white mb-2">
                  {currentMultiplier.toFixed(2)}x
                </div>
                <p className="text-white/80">Flying...</p>
              </div>
            )}

            {crashed && (
              <div>
                <div className="text-8xl mb-4">💥</div>
                <div className="text-6xl font-bold text-red-500 mb-2">
                  {crashPoint?.toFixed(2)}x
                </div>
                <p className="text-white/80 mb-4">Crashed!</p>
                <button
                  onClick={startNewRound}
                  className="bg-[#00ff88] text-black px-6 py-2 rounded-lg font-bold hover:bg-[#00dd77] transition"
                >
                  Next Round
                </button>
              </div>
            )}
          </div>

          {/* Bet Controls */}
          {!crashed && (
            <div className="bg-[#1a1a2e]/80 backdrop-blur rounded-lg p-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                <div>
                  <label className="block text-white text-sm mb-2">Bet Amount (UZS)</label>
                  <input
                    type="number"
                    value={betAmount}
                    onChange={(e) => setBetAmount(e.target.value)}
                    disabled={hasBet || isFlying}
                    className="w-full bg-[#0f3460] text-white px-4 py-3 rounded-lg border border-[#16213e] focus:border-[#00ff88] focus:outline-none disabled:opacity-50"
                    placeholder="Enter amount"
                  />
                  <div className="flex gap-2 mt-2">
                    {[1000, 5000, 10000, 50000].map((amount) => (
                      <button
                        key={amount}
                        onClick={() => setBetAmount(amount.toString())}
                        disabled={hasBet || isFlying}
                        className="flex-1 bg-[#0f3460] text-white px-2 py-1 rounded text-sm hover:bg-[#16213e] transition disabled:opacity-50"
                      >
                        {amount.toLocaleString()}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="block text-white text-sm mb-2">Auto Cashout (x)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={autoCashout}
                    onChange={(e) => setAutoCashout(e.target.value)}
                    disabled={hasBet}
                    className="w-full bg-[#0f3460] text-white px-4 py-3 rounded-lg border border-[#16213e] focus:border-[#00ff88] focus:outline-none disabled:opacity-50"
                    placeholder="Auto cashout multiplier"
                  />
                </div>
              </div>

              <div className="flex gap-4">
                {!hasBet && !isFlying && (
                  <button
                    onClick={placeBet}
                    className="flex-1 bg-[#00ff88] text-black px-6 py-3 rounded-lg font-bold hover:bg-[#00dd77] transition"
                  >
                    Place Bet
                  </button>
                )}

                {hasBet && isFlying && !crashed && (
                  <button
                    onClick={() => handleCashout()}
                    className="flex-1 bg-yellow-500 text-black px-6 py-3 rounded-lg font-bold hover:bg-yellow-600 transition animate-pulse"
                  >
                    💰 Cashout at {currentMultiplier.toFixed(2)}x
                  </button>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Game Info */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4">
            <p className="text-gray-400 text-sm mb-1">Current Bet</p>
            <p className="text-xl font-bold text-white">
              {hasBet ? `${betAmount} UZS` : 'No bet'}
            </p>
          </div>

          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4">
            <p className="text-gray-400 text-sm mb-1">Auto Cashout</p>
            <p className="text-xl font-bold text-white">
              {parseFloat(autoCashout) > 0 ? `${autoCashout}x` : 'Disabled'}
            </p>
          </div>

          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-4">
            <p className="text-gray-400 text-sm mb-1">Potential Win</p>
            <p className="text-xl font-bold text-[#00ff88]">
              {hasBet ? `${(parseFloat(betAmount) * currentMultiplier).toLocaleString()} UZS` : '-'}
            </p>
          </div>
        </div>

        {/* How to Play */}
        <div className="mt-6 bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6">
          <h3 className="text-xl font-bold text-white mb-4">📖 How to Play</h3>
          <ul className="space-y-2 text-gray-300">
            <li>• Place your bet before the plane takes off</li>
            <li>• Watch the multiplier increase as the plane flies</li>
            <li>• Cash out before it crashes to win!</li>
            <li>• Set auto-cashout to automatically collect winnings</li>
            <li>• The longer you wait, the higher the multiplier - but riskier!</li>
          </ul>
        </div>
      </div>
    </div>
  );
};

export default AviatorGame;
