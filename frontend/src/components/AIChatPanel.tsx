"use client"

import React, { useState, useEffect, useRef } from 'react';

interface Message {
  role: 'user' | 'bot';
  content: string;
}

export default function AIChatPanel() {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { role: 'bot', content: 'Bonjour ! Je suis Antigravity, votre analyste IA. Comment puis-je vous aider aujourd\'hui ?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/ai/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query: input }),
      });

      const data = await response.json();
      const botMessage: Message = { role: 'bot', content: data.reply };
      setMessages(prev => [...prev, botMessage]);
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, { role: 'bot', content: 'Erreur de connexion avec le cerveau IA.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="ai-chat-container">
      {/* Floating Button */}
      <button 
        className={`ai-chat-fab ${isOpen ? 'active' : ''}`}
        onClick={() => setIsOpen(!isOpen)}
        aria-label="Toggle AI Chat"
      >
        {isOpen ? '✕' : '🤖'}
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div className="ai-chat-window animate-slide-in">
          <div className="ai-chat-header">
            <div className="ai-chat-header-info">
              <span className="ai-status-indicator"></span>
              <h3>Antigravity Bridge</h3>
            </div>
            <span className="ai-badge">V32.0</span>
          </div>

          <div className="ai-chat-messages">
            {messages.map((msg, idx) => (
              <div key={idx} className={`ai-message-wrapper ${msg.role}`}>
                <div className={`ai-message-bubble ${msg.role}`}>
                  {msg.content}
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="ai-message-wrapper bot">
                <div className="ai-message-bubble bot typing">
                  <span>.</span><span>.</span><span>.</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="ai-chat-input-area">
            <input 
              type="text" 
              placeholder="Posez une question sur le marché..." 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSend()}
              disabled={isLoading}
            />
            <button onClick={handleSend} disabled={isLoading || !input.trim()}>
              ➤
            </button>
          </div>
        </div>
      )}

      <style jsx>{`
        .ai-chat-container {
          position: fixed;
          bottom: 2rem;
          right: 2rem;
          z-index: 9999;
          font-family: 'Inter', system-ui, sans-serif;
        }

        .ai-chat-fab {
          width: 60px;
          height: 60px;
          border-radius: 50%;
          background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
          border: none;
          color: white;
          font-size: 1.5rem;
          cursor: pointer;
          box-shadow: 0 4px 20px rgba(99, 102, 241, 0.4);
          transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .ai-chat-fab:hover {
          transform: scale(1.1);
          box-shadow: 0 6px 25px rgba(99, 102, 241, 0.5);
        }

        .ai-chat-fab.active {
          transform: rotate(90deg);
          background: #1e293b;
        }

        .ai-chat-window {
          position: absolute;
          bottom: 80px;
          right: 0;
          width: 380px;
          height: 550px;
          background: #0f172a;
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 20px;
          display: flex;
          flex-direction: column;
          overflow: hidden;
          box-shadow: 0 20px 50px rgba(0, 0, 0, 0.5);
          backdrop-filter: blur(10px);
        }

        .ai-chat-header {
          padding: 1.25rem;
          background: rgba(255, 255, 255, 0.03);
          border-bottom: 1px solid rgba(255, 255, 255, 0.05);
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .ai-chat-header-info {
          display: flex;
          align-items: center;
          gap: 10px;
        }

        .ai-status-indicator {
          width: 8px;
          height: 8px;
          background: #22c55e;
          border-radius: 50%;
          box-shadow: 0 0 10px #22c55e;
          animation: pulse 2s infinite;
        }

        .ai-chat-header h3 {
          margin: 0;
          font-size: 1rem;
          color: #f8fafc;
          font-weight: 600;
        }

        .ai-badge {
          font-size: 0.7rem;
          background: rgba(99, 102, 241, 0.2);
          color: #818cf8;
          padding: 2px 8px;
          border-radius: 10px;
          border: 1px solid rgba(99, 102, 241, 0.3);
        }

        .ai-chat-messages {
          flex: 1;
          padding: 1.25rem;
          overflow-y: auto;
          display: flex;
          flex-direction: column;
          gap: 15px;
        }

        .ai-message-wrapper {
          display: flex;
          width: 100%;
        }

        .ai-message-wrapper.user { justify-content: flex-end; }
        .ai-message-wrapper.bot { justify-content: flex-start; }

        .ai-message-bubble {
          max-width: 85%;
          padding: 10px 14px;
          border-radius: 15px;
          font-size: 0.9rem;
          line-height: 1.4;
        }

        .ai-message-bubble.user {
          background: #6366f1;
          color: white;
          border-bottom-right-radius: 2px;
        }

        .ai-message-bubble.bot {
          background: #1e293b;
          color: #e2e8f0;
          border-bottom-left-radius: 2px;
          border: 1px solid rgba(255, 255, 255, 0.05);
          white-space: pre-wrap;
        }

        .ai-chat-input-area {
          padding: 1rem;
          background: rgba(0, 0, 0, 0.2);
          display: flex;
          gap: 10px;
          align-items: center;
        }

        .ai-chat-input-area input {
          flex: 1;
          background: #1e293b;
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 12px;
          padding: 10px 15px;
          color: white;
          outline: none;
          font-size: 0.85rem;
        }

        .ai-chat-input-area input:focus {
          border-color: #6366f1;
        }

        .ai-chat-input-area button {
          background: #6366f1;
          border: none;
          color: white;
          width: 36px;
          height: 36px;
          border-radius: 10px;
          cursor: pointer;
          transition: background 0.2s;
        }

        .ai-chat-input-area button:hover:not(:disabled) {
          background: #4f46e5;
        }

        .ai-chat-input-area button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }

        .typing span {
          animation: blink 1.4s infinite both;
          font-size: 1.5rem;
          line-height: 0;
        }
        .typing span:nth-child(2) { animation-delay: 0.2s; }
        .typing span:nth-child(3) { animation-delay: 0.4s; }

        @keyframes pulse {
          0% { opacity: 1; }
          50% { opacity: 0.5; }
          100% { opacity: 1; }
        }

        @keyframes blink {
          0% { opacity: 0.2; }
          20% { opacity: 1; }
          100% { opacity: 0.2; }
        }

        .animate-slide-in {
          animation: slideIn 0.3s ease-out;
        }

        @keyframes slideIn {
          from { transform: translateY(20px); opacity: 0; }
          to { transform: translateY(0); opacity: 1; }
        }
      `}</style>
    </div>
  );
}
