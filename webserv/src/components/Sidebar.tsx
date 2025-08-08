import React from 'react';
import { Plus, MessageSquare, Trash2, Menu } from 'lucide-react';

interface SidebarProps {
  isOpen: boolean;
  onToggle: () => void;
  onNewChat: () => void;
  conversations: Array<{
    id: string;
    title: string;
    lastMessage: string;
    timestamp: Date;
  }>;
  currentConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
}

const Sidebar: React.FC<SidebarProps> = ({
  isOpen,
  onToggle,
  onNewChat,
  conversations,
  currentConversationId,
  onSelectConversation,
  onDeleteConversation,
}) => {
  return (
    <>
      {/* Mobile toggle button */}
      <button
        className="sidebar-toggle md:hidden"
        onClick={onToggle}
        aria-label="Toggle sidebar"
      >
        <Menu size={24} />
      </button>

      {/* Sidebar */}
      <aside className={`sidebar ${isOpen ? 'sidebar-open' : ''}`}>
        <div className="sidebar-header">
          <button className="new-chat-button" onClick={onNewChat}>
            <Plus size={20} />
            <span>New chat</span>
          </button>
          <button
            className="sidebar-close md:hidden"
            onClick={onToggle}
            aria-label="Close sidebar"
          >
            <Menu size={24} />
          </button>
        </div>

        <div className="conversations-list">
          {conversations.length === 0 ? (
            <div className="empty-conversations">
              <MessageSquare size={48} className="empty-icon" />
              <p>No conversations yet</p>
              <p className="empty-subtitle">Start a new chat to begin</p>
            </div>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                className={`conversation-item ${
                  currentConversationId === conv.id ? 'active' : ''
                }`}
                onClick={() => onSelectConversation(conv.id)}
              >
                <MessageSquare size={16} className="conversation-icon" />
                <div className="conversation-content">
                  <h4 className="conversation-title">{conv.title}</h4>
                  <p className="conversation-preview">{conv.lastMessage}</p>
                </div>
                <button
                  className="delete-button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                  aria-label="Delete conversation"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Overlay for mobile */}
      {isOpen && (
        <div
          className="sidebar-overlay md:hidden"
          onClick={onToggle}
          aria-hidden="true"
        />
      )}
    </>
  );
};

export default Sidebar;