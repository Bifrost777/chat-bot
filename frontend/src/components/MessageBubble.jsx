import { motion } from 'framer-motion';
import { User, Sparkles } from 'lucide-react';

export default function MessageBubble({ message, index }) {
  const isUser = message.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5, delay: index * 0.1 }}
      data-testid={`message-${message.id}`}
      className={`flex gap-4 ${isUser ? 'flex-row-reverse' : 'flex-row'} items-start`}
    >
      <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
        isUser 
          ? 'bg-gradient-to-br from-indigo-600 to-purple-700' 
          : 'bg-white/5 backdrop-blur-md border border-white/5'
      }`}>
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Sparkles className="w-4 h-4 text-indigo-400" />
        )}
      </div>

      <div className={`max-w-[85%] md:max-w-[70%] ${
        isUser
          ? 'bg-gradient-to-br from-indigo-600 to-purple-700 text-white rounded-2xl rounded-tr-sm'
          : 'bg-white/5 backdrop-blur-md border border-white/5 text-gray-100 rounded-2xl rounded-tl-sm'
      } px-6 py-4 shadow-lg`}>
        <p className="text-sm md:text-base leading-relaxed whitespace-pre-wrap break-words">{message.content}</p>
      </div>
    </motion.div>
  );
}