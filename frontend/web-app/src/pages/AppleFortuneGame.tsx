import React from 'react';
import { useNavigate } from 'react-router-dom';

const ${page}: React.FC<any> = () => {
  const navigate = useNavigate();
  return (
    <div className="min-h-screen bg-gradient-to-b from-[#0d0d1a] to-[#1a1a2e]">
      <div className="bg-[#1a1a2e] border-b border-[#0f3460] p-4">
        <button onClick={() => navigate('/')} className="text-white">← Back</button>
      </div>
      <div className="p-6 text-white text-center">
        <h1 className="text-2xl mb-4">${page}</h1>
        <p>Coming soon...</p>
      </div>
    </div>
  );
};

export default ${page};
