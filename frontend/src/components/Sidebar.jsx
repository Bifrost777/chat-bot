import { Plus, MessageSquare, Search, Menu, X, Trash2 } from 'lucide-react';
import { useState } from 'react';

export default function Sidebar({ chats, onNewChat, onSelectChat, selectedChatId, onDeleteChat, onSearch }) {
  const [isOpen, setIsOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const handleSearch = (e) => {
    const query = e.target.value;
    setSearchQuery(query);
    onSearch(query);
  };

  const SidebarContent = () => (
    <>
      <div className="p-4 border-b border-white/5">
        <button
          onClick={onNewChat}
          data-testid="new-chat-button"
          className="w-full flex items-center gap-3 px-4 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-700 text-white hover:from-indigo-500 hover:to-purple-600 transition-all shadow-lg shadow-indigo-500/20 font-medium"
        >
          <Plus className="w-5 h-5" />
          New Chat
        </button>
      </div>

      <div className="p-4 border-b border-white/5">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
          <input
            type="text"
            placeholder="Search chats..."
            data-testid="search-chat-input"
            value={searchQuery}
            onChange={handleSearch}
            className="w-full pl-10 pr-4 py-2 bg-white/5 backdrop-blur-md border border-white/10 rounded-lg text-sm text-gray-300 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 transition-all"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-2">
        {chats.length === 0 ? (
          <div className="text-center text-gray-500 text-sm py-8">
            No chats yet
          </div>
        ) : (
          chats.map((chat) => (
            <div
              key={chat.id}
              data-testid={`chat-item-${chat.id}`}
              className={`group flex items-center justify-between gap-3 px-4 py-3 rounded-lg cursor-pointer transition-all ${
                selectedChatId === chat.id
                  ? 'bg-white/10 text-white'
                  : 'text-gray-400 hover:text-white hover:bg-white/5'
              }`}
              onClick={() => onSelectChat(chat.id)}
            >
              <div className="flex items-center gap-3 flex-1 min-w-0">
                <MessageSquare className="w-4 h-4 flex-shrink-0" />
                <span className="text-sm truncate">{chat.title}</span>
              </div>
              <button
                data-testid={`delete-chat-${chat.id}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteChat(chat.id);
                }}
                className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-500/20 rounded transition-all"
              >
                <Trash2 className="w-4 h-4 text-red-400" />
              </button>
            </div>
          ))
        )}
      </div>
    </>
  );

  return (
    <>
      <button
        onClick={() => setIsOpen(!isOpen)}
        data-testid="mobile-menu-button"
        className="md:hidden fixed top-4 left-4 z-50 p-2 bg-black/40 backdrop-blur-xl border border-white/10 rounded-lg text-white"
      >
        {isOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
      </button>

      <div className="hidden md:flex flex-col w-[280px] h-screen fixed left-0 top-0 bg-black/40 backdrop-blur-xl border-r border-white/5 z-40">
        <SidebarContent />
      </div>

      {isOpen && (
        <>
          <div
            className="md:hidden fixed inset-0 bg-black/60 backdrop-blur-sm z-40"
            onClick={() => setIsOpen(false)}
          />
          <div className="md:hidden fixed inset-y-0 left-0 z-50 w-3/4 max-w-sm bg-black/90 backdrop-blur-xl border-r border-white/10 flex flex-col transform transition-transform">
            <SidebarContent />
          </div>
        </>
      )}
    </>
  );
}