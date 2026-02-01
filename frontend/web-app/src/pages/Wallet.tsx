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
  setUser: React.Dispatch<React.SetStateAction<any>>;
}

interface Transaction {
  id: number;
  transaction_id: string;
  type: string;
  amount: number;
  fee: number;
  status: string;
  payment_method: string | null;
  description: string | null;
  created_at: string;
}

const Wallet: React.FC<Props> = ({ user, setUser }) => {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'deposit' | 'withdraw' | 'history'>('deposit');
  const [depositAmount, setDepositAmount] = useState<string>('');
  const [selectedMethod, setSelectedMethod] = useState<string>('click');
  const [withdrawAmount, setWithdrawAmount] = useState<string>('');
  const [paymentDetails, setPaymentDetails] = useState<string>('');
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(false);

  const paymentMethods = [
    { id: 'click', name: 'Click', icon: '💳', fee: 0 },
    { id: 'payme', name: 'Payme', icon: '💰', fee: 1.2 },
    { id: 'apelsin', name: 'Apelsin', icon: '🍊', fee: 1.5 },
    { id: 'usdt', name: 'USDT (TRC20)', icon: '₮', fee: 0 },
    { id: 'card', name: 'Bank Card', icon: '💳', fee: 2.0 },
  ];

  useEffect(() => {
    if (activeTab === 'history') {
      fetchTransactions();
    }
  }, [activeTab]);

  const fetchTransactions = async () => {
    try {
      const response = await axios.get('/api/payments/transactions');
      if (response.data.success) {
        setTransactions(response.data.transactions);
      }
    } catch (error) {
      console.error('Failed to fetch transactions:', error);
    }
  };

  const handleDeposit = async () => {
    const amount = parseFloat(depositAmount);
    
    if (isNaN(amount) || amount < 10000) {
      toast.error('Minimum deposit is 10,000 UZS');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post('/api/payments/deposit/initiate', {
        amount,
        payment_method: selectedMethod,
      });

      if (response.data.success) {
        const transactionId = response.data.transaction_id;
        toast.success('Deposit initiated! Redirecting to payment...');
        
        // For mock payment, auto-complete
        setTimeout(async () => {
          try {
            await axios.post(`/api/payments/deposit/mock/complete/${transactionId}`);
            toast.success(`✅ Deposit successful! +${amount.toLocaleString()} UZS`);
            
            // Refresh user balance
            const userResponse = await axios.get('/api/user/balance');
            if (userResponse.data.success) {
              setUser((prev: any) => ({
                ...prev,
                balance: userResponse.data.balance.main,
                bonus_balance: userResponse.data.balance.bonus,
              }));
            }
            
            setDepositAmount('');
          } catch (error) {
            toast.error('Payment failed');
          }
        }, 2000);
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Deposit failed');
    } finally {
      setLoading(false);
    }
  };

  const handleWithdraw = async () => {
    const amount = parseFloat(withdrawAmount);
    
    if (isNaN(amount) || amount < 50000) {
      toast.error('Minimum withdrawal is 50,000 UZS');
      return;
    }

    if (!paymentDetails.trim()) {
      toast.error('Please enter payment details');
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post('/api/payments/withdraw/request', {
        amount,
        payment_details: paymentDetails,
      });

      if (response.data.success) {
        toast.success('Withdrawal request submitted! Processing time: 1-24 hours');
        
        // Refresh balance
        const userResponse = await axios.get('/api/user/balance');
        if (userResponse.data.success) {
          setUser((prev: any) => ({
            ...prev,
            balance: userResponse.data.balance.main,
            bonus_balance: userResponse.data.balance.bonus,
          }));
        }
        
        setWithdrawAmount('');
        setPaymentDetails('');
      }
    } catch (error: any) {
      toast.error(error.response?.data?.detail || 'Withdrawal failed');
    } finally {
      setLoading(false);
    }
  };

  const selectedMethodInfo = paymentMethods.find(m => m.id === selectedMethod);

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
          <h1 className="text-2xl font-bold text-white">💰 Wallet</h1>
          <div className="w-20"></div>
        </div>
      </div>

      <div className="max-w-6xl mx-auto p-6">
        {/* Balance Display */}
        <div className="grid grid-cols-2 gap-4 mb-6">
          <div className="bg-gradient-to-r from-blue-600 to-blue-800 rounded-lg p-6">
            <p className="text-white/80 text-sm mb-2">Main Balance</p>
            <p className="text-3xl font-bold text-white">
              {user.balance.toLocaleString()} UZS
            </p>
          </div>
          <div className="bg-gradient-to-r from-green-600 to-green-800 rounded-lg p-6">
            <p className="text-white/80 text-sm mb-2">Bonus Balance</p>
            <p className="text-3xl font-bold text-white">
              {user.bonus_balance.toLocaleString()} UZS
            </p>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 mb-6">
          <button
            onClick={() => setActiveTab('deposit')}
            className={`flex-1 py-3 rounded-lg font-semibold transition ${
              activeTab === 'deposit'
                ? 'bg-[#00ff88] text-black'
                : 'bg-[#1a1a2e] text-white border border-[#0f3460]'
            }`}
          >
            Deposit
          </button>
          <button
            onClick={() => setActiveTab('withdraw')}
            className={`flex-1 py-3 rounded-lg font-semibold transition ${
              activeTab === 'withdraw'
                ? 'bg-[#00ff88] text-black'
                : 'bg-[#1a1a2e] text-white border border-[#0f3460]'
            }`}
          >
            Withdraw
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`flex-1 py-3 rounded-lg font-semibold transition ${
              activeTab === 'history'
                ? 'bg-[#00ff88] text-black'
                : 'bg-[#1a1a2e] text-white border border-[#0f3460]'
            }`}
          >
            History
          </button>
        </div>

        {/* Deposit Tab */}
        {activeTab === 'deposit' && (
          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6">
            <h3 className="text-xl font-bold text-white mb-4">💳 Deposit Funds</h3>

            {/* Payment Methods */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3 mb-6">
              {paymentMethods.map((method) => (
                <button
                  key={method.id}
                  onClick={() => setSelectedMethod(method.id)}
                  className={`p-4 rounded-lg border-2 transition ${
                    selectedMethod === method.id
                      ? 'border-[#00ff88] bg-[#0f3460]'
                      : 'border-[#0f3460] bg-transparent'
                  }`}
                >
                  <div className="text-3xl mb-2">{method.icon}</div>
                  <p className="text-white text-sm font-semibold">{method.name}</p>
                  <p className="text-gray-400 text-xs">{method.fee}% fee</p>
                </button>
              ))}
            </div>

            {/* Amount Input */}
            <div className="mb-4">
              <label className="block text-white text-sm mb-2">Amount (UZS)</label>
              <input
                type="number"
                value={depositAmount}
                onChange={(e) => setDepositAmount(e.target.value)}
                className="w-full bg-[#0f3460] text-white px-4 py-3 rounded-lg border border-[#16213e] focus:border-[#00ff88] focus:outline-none"
                placeholder="Minimum: 10,000 UZS"
              />
            </div>

            {/* Quick amounts */}
            <div className="grid grid-cols-4 gap-2 mb-6">
              {[10000, 50000, 100000, 500000].map((amount) => (
                <button
                  key={amount}
                  onClick={() => setDepositAmount(amount.toString())}
                  className="bg-[#0f3460] text-white px-3 py-2 rounded-lg hover:bg-[#16213e] transition"
                >
                  {(amount / 1000).toFixed(0)}K
                </button>
              ))}
            </div>

            {/* Fee Info */}
            {selectedMethodInfo && parseFloat(depositAmount) > 0 && (
              <div className="bg-[#0f3460] rounded-lg p-4 mb-6">
                <div className="flex justify-between mb-2">
                  <span className="text-gray-400">Amount:</span>
                  <span className="text-white font-semibold">
                    {parseFloat(depositAmount).toLocaleString()} UZS
                  </span>
                </div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-400">Fee ({selectedMethodInfo.fee}%):</span>
                  <span className="text-white font-semibold">
                    {((parseFloat(depositAmount) * selectedMethodInfo.fee) / 100).toLocaleString()} UZS
                  </span>
                </div>
                <div className="border-t border-[#16213e] pt-2 mt-2">
                  <div className="flex justify-between">
                    <span className="text-white font-bold">Total:</span>
                    <span className="text-[#00ff88] font-bold text-lg">
                      {(parseFloat(depositAmount) + (parseFloat(depositAmount) * selectedMethodInfo.fee) / 100).toLocaleString()} UZS
                    </span>
                  </div>
                </div>
              </div>
            )}

            <button
              onClick={handleDeposit}
              disabled={loading || !depositAmount}
              className="w-full bg-[#00ff88] text-black py-3 rounded-lg font-bold hover:bg-[#00dd77] transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Processing...' : 'Deposit Now'}
            </button>
          </div>
        )}

        {/* Withdraw Tab */}
        {activeTab === 'withdraw' && (
          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6">
            <h3 className="text-xl font-bold text-white mb-4">💸 Withdraw Funds</h3>

            {/* Info */}
            <div className="bg-yellow-500/10 border border-yellow-500/20 rounded-lg p-4 mb-6">
              <p className="text-yellow-500 text-sm">
                ℹ️ Minimum: 50,000 UZS | Fee: 1.5% | Limit: 3 per day | Time: 1-24 hours
              </p>
            </div>

            {/* Amount */}
            <div className="mb-4">
              <label className="block text-white text-sm mb-2">Amount (UZS)</label>
              <input
                type="number"
                value={withdrawAmount}
                onChange={(e) => setWithdrawAmount(e.target.value)}
                className="w-full bg-[#0f3460] text-white px-4 py-3 rounded-lg border border-[#16213e] focus:border-[#00ff88] focus:outline-none"
                placeholder="Minimum: 50,000 UZS"
              />
            </div>

            {/* Payment Details */}
            <div className="mb-6">
              <label className="block text-white text-sm mb-2">
                Card Number / Wallet Address
              </label>
              <input
                type="text"
                value={paymentDetails}
                onChange={(e) => setPaymentDetails(e.target.value)}
                className="w-full bg-[#0f3460] text-white px-4 py-3 rounded-lg border border-[#16213e] focus:border-[#00ff88] focus:outline-none"
                placeholder="Enter your card number or wallet"
              />
            </div>

            {/* Fee Info */}
            {parseFloat(withdrawAmount) >= 50000 && (
              <div className="bg-[#0f3460] rounded-lg p-4 mb-6">
                <div className="flex justify-between mb-2">
                  <span className="text-gray-400">Withdrawal amount:</span>
                  <span className="text-white font-semibold">
                    {parseFloat(withdrawAmount).toLocaleString()} UZS
                  </span>
                </div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-400">Fee (1.5%):</span>
                  <span className="text-white font-semibold">
                    {(parseFloat(withdrawAmount) * 0.015).toLocaleString()} UZS
                  </span>
                </div>
                <div className="border-t border-[#16213e] pt-2 mt-2">
                  <div className="flex justify-between">
                    <span className="text-white font-bold">You will receive:</span>
                    <span className="text-[#00ff88] font-bold text-lg">
                      {(parseFloat(withdrawAmount) - parseFloat(withdrawAmount) * 0.015).toLocaleString()} UZS
                    </span>
                  </div>
                </div>
              </div>
            )}

            <button
              onClick={handleWithdraw}
              disabled={loading || !withdrawAmount || !paymentDetails}
              className="w-full bg-[#00ff88] text-black py-3 rounded-lg font-bold hover:bg-[#00dd77] transition disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Processing...' : 'Request Withdrawal'}
            </button>
          </div>
        )}

        {/* History Tab */}
        {activeTab === 'history' && (
          <div className="bg-[#1a1a2e] border border-[#0f3460] rounded-lg p-6">
            <h3 className="text-xl font-bold text-white mb-4">📋 Transaction History</h3>

            {transactions.length === 0 ? (
              <div className="text-center py-12">
                <p className="text-gray-400 text-lg mb-2">No transactions yet</p>
                <p className="text-gray-500 text-sm">Your transaction history will appear here</p>
              </div>
            ) : (
              <div className="space-y-3">
                {transactions.map((tx) => (
                  <div
                    key={tx.id}
                    className="bg-[#0f3460] rounded-lg p-4 flex items-center justify-between"
                  >
                    <div className="flex items-center gap-4">
                      <div className="text-3xl">
                        {tx.type === 'deposit' ? '💳' : '💸'}
                      </div>
                      <div>
                        <p className="text-white font-semibold capitalize">{tx.type}</p>
                        <p className="text-gray-400 text-sm">{new Date(tx.created_at).toLocaleDateString()}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className={`font-bold text-lg ${tx.type === 'deposit' ? 'text-[#00ff88]' : 'text-red-500'}`}>
                        {tx.type === 'deposit' ? '+' : '-'}{tx.amount.toLocaleString()} UZS
                      </p>
                      <p className={`text-xs ${
                        tx.status === 'completed' ? 'text-[#00ff88]' : 
                        tx.status === 'pending' ? 'text-yellow-500' : 'text-red-500'
                      }`}>
                        {tx.status.toUpperCase()}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default Wallet;
