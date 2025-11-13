import { useState, useEffect } from 'react';

export function useSimpleResearchChat(prompt, setMessages) {
  const [phase, setPhase] = useState('idle'); // 'idle', 'researching', 'done', 'error'
  const [currentView, setCurrentView] = useState('browser'); // Default to browser for research
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!prompt) {
      console.log('⏸️ useSimpleResearchChat: No prompt, skipping');
      return;
    }

    console.log('🔄 useSimpleResearchChat: Starting with prompt:', prompt);

    // Reset state for new prompt
    setPhase('researching');
    setCurrentView('browser'); // Default to browser view for research
    setIsProcessing(true);
    setError(null);
    
    // Make API call to simple research chat
    const researchChat = async () => {
      try {
        console.log('📡 Making research request to simple research chat...');
        
        const response = await fetch('http://localhost:8002/api/simple-research-chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: prompt
          }),
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        console.log('✅ Research response received:', data);

        // Add research assistant response to messages
        setMessages(prev => [...prev, {
          agent: 'Research Assistant',
          content: data.response || 'Research completed',
          phase: 'done',
          tools_used: data.tools_used || [],
          timestamp: data.timestamp
        }]);

        setPhase('done');
        setIsProcessing(false);
        
        // Set appropriate view based on tools used
        if (data.tools_used && data.tools_used.includes('browser_use')) {
          setCurrentView('browser');
        }

      } catch (error) {
        console.error('❌ Research chat error:', error);
        setError(`Research failed: ${error.message}`);
        setPhase('error');
        setIsProcessing(false);
        
        // Add error message to chat
        setMessages(prev => [...prev, {
          agent: 'Research Assistant',
          content: `I encountered an error while researching: ${error.message}`,
          phase: 'error'
        }]);
      }
    };

    researchChat();
    
  }, [prompt, setMessages]);

  // Method to manually stop the research chat
  const stopResearch = () => {
    setPhase('idle');
    setIsProcessing(false);
    setError(null);
  };

  // Method to clear messages and start fresh
  const clearSession = () => {
    stopResearch();
    setMessages([]);
    console.log('🗑️ Simple research chat session cleared');
  };

  return {
    phase,
    currentView,
    isProcessing,
    error,
    stopResearch,
    clearSession
  };
}