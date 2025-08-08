import { useState, useRef, useEffect } from 'react';
import './App.css';
import Sidebar from './components/Sidebar';
import ChatMessage from './components/ChatMessage';
import MessageInput from './components/MessageInput';
import { Moon, Sun } from 'lucide-react';

interface Message {
  id: string;
  sender: 'user' | 'bot';
  text: string;
  timestamp: Date;
}

interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  lastMessage: string;
  timestamp: Date;
}

const API_BASE = 'http://localhost:8000';

// Simple intent router: use the working simple endpoints
function getEndpointForMessage(msg: string): { endpoint: string; payload: any } {
  const lower = msg.toLowerCase();
  
  // For now, use simple_chat for all messages since it works with Scripbox API
  return {
    endpoint: "/simple_chat",
    payload: { message: msg, conversation_id: "web_chat" },
  };
}

function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [darkMode, setDarkMode] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Get current conversation
  const currentConversation = conversations.find(c => c.id === currentConversationId);
  const messages = currentConversation?.messages || [];

  // Initialize with welcome message
  useEffect(() => {
    if (conversations.length === 0) {
      handleNewChat();
    }
  }, []);

  // Apply theme
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', darkMode ? 'dark' : 'light');
  }, [darkMode]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleNewChat = () => {
    const newConversation: Conversation = {
      id: `conv-${Date.now()}`,
      title: 'New Chat',
      messages: [{
        id: `msg-${Date.now()}`,
        sender: 'bot',
        text: 'Hello! I am your Mutual Fund Insights Assistant powered by Scripbox API. Ask me about mutual funds, fund performance, top funds, or any investment-related questions!',
        timestamp: new Date(),
      }],
      lastMessage: 'New conversation started',
      timestamp: new Date(),
    };
    setConversations([...conversations, newConversation]);
    setCurrentConversationId(newConversation.id);
    setSidebarOpen(false);
  };

  const handleSelectConversation = (id: string) => {
    setCurrentConversationId(id);
    setSidebarOpen(false);
  };

  const handleDeleteConversation = (id: string) => {
    const newConversations = conversations.filter(c => c.id !== id);
    setConversations(newConversations);
    
    if (currentConversationId === id) {
      if (newConversations.length > 0) {
        setCurrentConversationId(newConversations[newConversations.length - 1].id);
      } else {
        handleNewChat();
      }
    }
  };

  const generateTitle = (userMessage: string): string => {
    // Simple title generation - take first 40 chars
    return userMessage.length > 40 
      ? userMessage.substring(0, 37) + '...' 
      : userMessage;
  };

  const handleSendMessage = async (userInput: string) => {
    if (!currentConversationId) {
      handleNewChat();
      return;
    }

    setError(null);
    
    // Add user message
    const userMessage: Message = {
      id: `msg-${Date.now()}`,
      sender: 'user',
      text: userInput,
      timestamp: new Date(),
    };

    // Update conversation
    setConversations(prevConversations => 
      prevConversations.map(conv => {
        if (conv.id === currentConversationId) {
          const updatedMessages = [...conv.messages, userMessage];
          return {
            ...conv,
            messages: updatedMessages,
            lastMessage: userInput,
            timestamp: new Date(),
            // Update title if this is the first real message
            title: conv.messages.length <= 1 ? generateTitle(userInput) : conv.title,
          };
        }
        return conv;
      })
    );

    setLoading(true);

    try {
      const { endpoint, payload } = getEndpointForMessage(userInput);
      // Always add the user's message to the payload for LLM context
      if (!payload.user_prompt) payload.user_prompt = userInput;
      
      const res = await fetch(API_BASE + endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      
      if (!res.ok) throw new Error('Server error');
      
      const data = await res.json();
      const botText = data.response || data.summary || data.structure?.summary || data.error || 'No response.';
      
      // Add bot response
      const botMessage: Message = {
        id: `msg-${Date.now()}-bot`,
        sender: 'bot',
        text: botText,
        timestamp: new Date(),
      };

      setConversations(prevConversations => 
        prevConversations.map(conv => {
          if (conv.id === currentConversationId) {
            return {
              ...conv,
              messages: [...conv.messages, botMessage],
              lastMessage: botText.substring(0, 50) + '...',
              timestamp: new Date(),
            };
          }
          return conv;
        })
      );
    } catch (err: any) {
      const errorMessage = 'Sorry, something went wrong. Please try again.';
      setError('Failed to get response from server.');
      
      // Add error message as bot response
      const errorBotMessage: Message = {
        id: `msg-${Date.now()}-error`,
        sender: 'bot',
        text: errorMessage,
        timestamp: new Date(),
      };

      setConversations(prevConversations => 
        prevConversations.map(conv => {
          if (conv.id === currentConversationId) {
            return {
              ...conv,
              messages: [...conv.messages, errorBotMessage],
              lastMessage: errorMessage,
              timestamp: new Date(),
            };
          }
          return conv;
        })
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <Sidebar
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen(!sidebarOpen)}
        onNewChat={handleNewChat}
        conversations={conversations}
        currentConversationId={currentConversationId}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
      />

      <main className="main-content">
        <header className="chat-header">
          <h1 className="chat-title">MCP Insights Assistant</h1>
          <button
            className="theme-toggle"
            onClick={() => setDarkMode(!darkMode)}
            aria-label="Toggle theme"
          >
            {darkMode ? <Sun size={20} /> : <Moon size={20} />}
          </button>
        </header>

        <div className="chat-container">
          <div className="messages-container">
            {messages.length === 0 ? (
              <div className="empty-chat">
                <h2>How can I help you today?</h2>
                <p>Ask me about mutual fund performance, search for funds, or explore your data.</p>
              </div>
            ) : (
              messages.map((message) => (
                <ChatMessage key={message.id} message={message} />
              ))
            )}
            {loading && (
              <div className="loading-message">
                <div className="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
                <span className="loading-text">Assistant is thinking...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <MessageInput
            onSendMessage={handleSendMessage}
            isLoading={loading}
            placeholder="Ask about mutual funds, top performing funds, investment advice..."
          />
          
          {error && (
            <div className="error-message">
              <p>{error}</p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;