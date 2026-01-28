import { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import FloatingLines from './components/FloatingLines';
import GradientText from './components/GradientText';
import Sidebar from './components/Sidebar';
import MessageBubble from './components/MessageBubble';
import { Send, Loader2 } from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [chats, setChats] = useState([]);
  const [selectedChatId, setSelectedChatId] = useState(null);
  const [currentChat, setCurrentChat] = useState(null);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [streamingMessage, setStreamingMessage] = useState('');
  const messagesEndRef = useRef(null);
  const [allChats, setAllChats] = useState([]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [currentChat, streamingMessage]);

  useEffect(() => {
    loadChats();
  }, []);

  const loadChats = async () => {
    try {
      const response = await axios.get(`${API}/chats`);
      setChats(response.data);
      setAllChats(response.data);
    } catch (error) {
      console.error('Error loading chats:', error);
    }
  };

  const handleNewChat = async () => {
    try {
      const response = await axios.post(`${API}/chat/new`, {
        title: 'New Chat'
      });
      const newChat = response.data;
      setChats([newChat, ...chats]);
      setAllChats([newChat, ...allChats]);
      setSelectedChatId(newChat.id);
      setCurrentChat(newChat);
    } catch (error) {
      console.error('Error creating chat:', error);
    }
  };

  const handleSelectChat = async (chatId) => {
    try {
      const response = await axios.get(`${API}/chat/${chatId}`);
      setCurrentChat(response.data);
      setSelectedChatId(chatId);
    } catch (error) {
      console.error('Error loading chat:', error);
    }
  };

  const handleDeleteChat = async (chatId) => {
    try {
      await axios.delete(`${API}/chat/${chatId}`);
      const updatedChats = chats.filter(chat => chat.id !== chatId);
      setChats(updatedChats);
      setAllChats(updatedChats);
      if (selectedChatId === chatId) {
        setSelectedChatId(null);
        setCurrentChat(null);
      }
    } catch (error) {
      console.error('Error deleting chat:', error);
    }
  };

  const handleSearch = async (query) => {
    if (!query.trim()) {
      setChats(allChats);
      return;
    }

    try {
      const response = await axios.get(`${API}/chats/search/${encodeURIComponent(query)}`);
      setChats(response.data);
    } catch (error) {
      console.error('Error searching chats:', error);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    let chatId = selectedChatId;

    if (!chatId) {
      const response = await axios.post(`${API}/chat/new`, { title: 'New Chat' });
      chatId = response.data.id;
      setSelectedChatId(chatId);
      setCurrentChat(response.data);
      setChats([response.data, ...chats]);
      setAllChats([response.data, ...allChats]);
    }

    const messageContent = input;
    setInput('');
    setIsLoading(true);
    setStreamingMessage('');

    try {
      const response = await fetch(`${API}/chat/${chatId}/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ content: messageContent }),
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop();

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'token') {
                setStreamingMessage(prev => prev + data.content);
              } else if (data.type === 'done') {
                setStreamingMessage('');
                const updatedChat = await axios.get(`${API}/chat/${chatId}`);
                setCurrentChat(updatedChat.data);
                await loadChats();
              } else if (data.type === 'title_update') {
                await loadChats();
              }
            } catch (err) {
              console.error('Error parsing SSE:', err);
            }
          }
        }
      }
    } catch (error) {
      console.error('Error sending message:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="h-screen w-screen overflow-hidden bg-[#030712] text-white">
      <FloatingLines
        linesGradient={['#8B5CF6', '#EC4899', '#A78BFA', '#F472B6']}
        enabledWaves={['top', 'middle', 'bottom']}
        lineCount={[8, 6, 8]}
        lineDistance={[4, 5, 4]}
        topWavePosition={{ x: 15.0, y: 0.6, rotate: -0.5 }}
        middleWavePosition={{ x: 8.0, y: 0.0, rotate: 0.3 }}
        bottomWavePosition={{ x: 3.0, y: -0.8, rotate: 0.5 }}
        animationSpeed={1.2}
        bendRadius={5}
        bendStrength={-0.5}
        interactive={true}
        parallax={true}
      />

      <Sidebar
        chats={chats}
        onNewChat={handleNewChat}
        onSelectChat={handleSelectChat}
        selectedChatId={selectedChatId}
        onDeleteChat={handleDeleteChat}
        onSearch={handleSearch}
      />

      <div className="md:ml-[280px] h-full flex flex-col">
        <div className="flex-1 overflow-y-auto px-4 md:px-8 pt-20 md:pt-8 pb-32">
          {!currentChat || currentChat.messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <GradientText
                colors={['#8B5CF6', '#EC4899', '#F472B6', '#A78BFA']}
                animationSpeed={8}
                className="text-4xl md:text-6xl font-bold mb-4"
              >
                Welcome to AI Chat
              </GradientText>
              <p className="text-gray-400 text-lg max-w-2xl">
                Start a conversation with your AI assistant. Ask anything, get instant responses.
              </p>
            </div>
          ) : (
            <div className="max-w-4xl mx-auto space-y-6">
              {currentChat.messages.map((message, index) => (
                <MessageBubble key={message.id} message={message} index={index} />
              ))}
              {streamingMessage && (
                <MessageBubble
                  message={{ id: 'streaming', role: 'assistant', content: streamingMessage }}
                  index={currentChat.messages.length}
                />
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        <div className="fixed bottom-0 left-0 md:left-[280px] right-0 p-4 md:p-8 bg-gradient-to-t from-[#030712] via-[#030712]/80 to-transparent backdrop-blur-sm">
          <form onSubmit={handleSendMessage} className="max-w-4xl mx-auto">
            <div className="relative">
              <div className="absolute inset-0 bg-gradient-to-r from-purple-600/20 via-pink-600/20 to-purple-600/20 rounded-2xl blur-xl"></div>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask me anything or upload an image..."
                data-testid="message-input"
                disabled={isLoading}
                className="relative w-full bg-gray-900/40 backdrop-blur-2xl border border-white/20 rounded-2xl px-6 py-4 pr-14 text-base md:text-lg text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-purple-500/50 focus:border-purple-500/50 shadow-[0_8px_32px_0_rgba(139,92,246,0.15)] transition-all disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={isLoading || !input.trim()}
                data-testid="send-button"
                className="absolute right-3 top-1/2 -translate-y-1/2 p-2.5 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 rounded-xl text-white transition-all shadow-lg shadow-purple-500/30 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

export default App;