import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { User, Bot, Copy, Check } from 'lucide-react';
import { useState } from 'react';

interface ChatMessageProps {
  message: {
    id: string;
    sender: 'user' | 'bot';
    text: string;
    timestamp: Date;
  };
}

const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={`message-wrapper ${message.sender}`}>
      <div className="message-avatar">
        {message.sender === 'user' ? (
          <div className="avatar user-avatar">
            <User size={20} />
          </div>
        ) : (
          <div className="avatar bot-avatar">
            <Bot size={20} />
          </div>
        )}
      </div>
      <div className="message-content">
        <div className="message-header">
          <span className="message-sender">
            {message.sender === 'user' ? 'You' : 'Assistant'}
          </span>
          <span className="message-time">
            {message.timestamp.toLocaleTimeString([], { 
              hour: '2-digit', 
              minute: '2-digit' 
            })}
          </span>
        </div>
        <div className="message-body">
          {message.sender === 'user' ? (
            <p>{message.text}</p>
          ) : (
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '');
                  const codeString = String(children).replace(/\n$/, '');
                  
                  return !inline && match ? (
                    <div className="code-block">
                      <div className="code-header">
                        <span className="code-language">{match[1]}</span>
                        <button
                          className="copy-button"
                          onClick={() => {
                            navigator.clipboard.writeText(codeString);
                          }}
                        >
                          <Copy size={14} />
                          <span>Copy code</span>
                        </button>
                      </div>
                      <pre className={className}>
                        <code {...props} className={className}>
                          {children}
                        </code>
                      </pre>
                    </div>
                  ) : (
                    <code {...props} className={`inline-code ${className || ''}`}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {message.text}
            </ReactMarkdown>
          )}
        </div>
        {message.sender === 'bot' && (
          <div className="message-actions">
            <button
              className="action-button"
              onClick={handleCopy}
              title="Copy message"
            >
              {copied ? <Check size={16} /> : <Copy size={16} />}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default ChatMessage;