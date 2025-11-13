import { useState, useEffect, useRef } from 'react';

export function useResearchChat(prompt, setMessages) {
  const [phase, setPhase] = useState('idle'); // 'idle', 'researching', 'done', 'error'
  const [currentView, setCurrentView] = useState('terminal'); // Default to terminal
  const [eventSource, setEventSource] = useState(null); // For streaming responses
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('disconnected'); // 'connecting', 'connected', 'disconnected', 'error'
  const retryCount = useRef(0);
  const maxRetries = 3;

  // Generate or retrieve session ID from localStorage
  useEffect(() => {
    const savedSessionId = localStorage.getItem('researchChatSessionId');
    if (savedSessionId) {
      setSessionId(savedSessionId);
    } else {
      const newSessionId = `research_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      setSessionId(newSessionId);
      localStorage.setItem('researchChatSessionId', newSessionId);
    }
  }, []);

  // Connection retry logic
  const createConnection = (url, promptText, isRetry = false) => {
    console.log('🔄 Creating Research Chat connection:', url, isRetry ? '(retry)' : '');
    
    setConnectionStatus('connecting');
    const evtSource = new EventSource(url);
    setEventSource(evtSource);

    evtSource.onopen = () => {
      console.log('✅ Research chat connection opened');
      setConnectionStatus('connected');
      retryCount.current = 0; // Reset retry count on successful connection
    };

    evtSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        switch (data.type) {
          case 'message_chunk':
            // Stream chunks of the response
            setMessages(prev => {
              const lastMessage = prev[prev.length - 1];
              if (lastMessage && lastMessage.agent === 'Research Assistant') {
                // Update existing message
                return [
                  ...prev.slice(0, -1),
                  {
                    ...lastMessage,
                    content: (lastMessage.content || '') + data.content
                  }
                ];
              } else {
                // Start new message
                return [...prev, {
                  agent: 'Research Assistant',
                  content: data.content,
                  phase: 'researching',
                  sessionId: sessionId
                }];
              }
            });
            break;
            
          case 'message_complete':
            console.log('✅ Research chat message completed');
            setPhase('done');
            setIsProcessing(false);
            setConnectionStatus('disconnected');
            break;
            
          case 'tool_execution':
            // Log tool usage to chat
            setMessages(prev => [...prev, {
              agent: 'System',
              content: `🔧 Using ${data.tool} tool: ${data.action || data.command || 'executing'}`,
              phase: 'researching',
              sessionId: sessionId
            }]);
            
            // Update current view based on tool type
            if (data.tool === 'terminal') {
              setCurrentView('terminal');
            } else if (data.tool === 'browser') {
              setCurrentView('browser');
            } else if (data.tool === 'code') {
              setCurrentView('terminal'); // Default to terminal for code analysis
            }
            break;
            
          case 'tool_result':
            // Show tool execution results
            setMessages(prev => [...prev, {
              agent: 'System',
              content: `${data.message} - ${data.status}`,
              phase: 'researching',
              sessionId: sessionId
            }]);
            break;
            
          case 'error':
            console.error('❌ Research chat error:', data.content);
            setError(data.content);
            setPhase('error');
            setIsProcessing(false);
            setConnectionStatus('error');
            evtSource.close();
            break;
        }
      } catch (parseError) {
        console.error('❌ Failed to parse research chat message:', parseError, 'Raw data:', event.data);
        setError('Failed to parse server response');
        setPhase('error');
        setIsProcessing(false);
        setConnectionStatus('error');
        evtSource.close();
      }
    };
    
    evtSource.onerror = (error) => {
      console.error('❌ Research chat connection error:', error);
      setConnectionStatus('error');
      
      // Implement retry logic for connection errors
      if (retryCount.current < maxRetries && !isRetry) {
        retryCount.current++;
        console.log(`🔄 Retrying connection (${retryCount.current}/${maxRetries})...`);
        
        evtSource.close();
        
        // Retry after a delay
        setTimeout(() => {
          if (promptText && sessionId) {
            const retryUrl = `http://localhost:8002/api/chat/research?message=${encodeURIComponent(promptText)}&session_id=${sessionId}`;
            createConnection(retryUrl, promptText, true);
          }
        }, 1000 * retryCount.current); // Exponential backoff
      } else {
        setError('Connection failed after multiple attempts');
        setPhase('error');
        setIsProcessing(false);
        evtSource.close();
      }
    };
    
    return evtSource;
  };

  useEffect(() => {
    if (!prompt || !sessionId) {
      console.log('⏸️ useResearchChat: No prompt or session ID, skipping');
      return;
    }

    console.log('🔄 useResearchChat: Starting with prompt:', prompt, 'Session:', sessionId);

    // Reset state for new prompt
    setPhase('researching');
    setCurrentView('terminal');
    setIsProcessing(true);
    setError(null);
    
    // Use the correct research endpoint with session management
    const url = `http://localhost:8002/api/chat/research?message=${encodeURIComponent(prompt)}&session_id=${sessionId}`;
    console.log('📡 Creating Research Chat EventSource:', url);
    
    const evtSource = createConnection(url, prompt);
    
    return () => {
      if (evtSource) {
        evtSource.close();
        setEventSource(null);
        setConnectionStatus('disconnected');
      }
    };
  }, [prompt, setMessages, sessionId]);

  // Method to manually stop the research chat
  const stopResearch = () => {
    if (eventSource) {
      eventSource.close();
      setEventSource(null);
    }
    setPhase('idle');
    setIsProcessing(false);
    setConnectionStatus('disconnected');
    retryCount.current = 0;
  };

  // Method to clear session and start fresh
  const clearSession = () => {
    stopResearch();
    const newSessionId = `research_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    setSessionId(newSessionId);
    localStorage.setItem('researchChatSessionId', newSessionId);
    setMessages([]); // Clear chat messages
    console.log('🗑️ Research chat session cleared, new session:', newSessionId);
  };

  // Method to reconnect with current session
  const reconnect = () => {
    if (eventSource) {
      eventSource.close();
    }
    setConnectionStatus('disconnected');
    retryCount.current = 0;
    
    // Trigger reconnection by re-running the effect (if there's a prompt)
    if (prompt) {
      console.log('🔄 Reconnecting research chat...');
      setPhase('researching');
    }
  };

  return {
    phase,
    currentView,
    isProcessing,
    error,
    sessionId,
    connectionStatus,
    stopResearch,
    clearSession,
    reconnect
  };
}