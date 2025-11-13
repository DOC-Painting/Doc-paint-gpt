// Frontend Integration Example
// Update your chat hooks to use MetaGPT endpoints

// Example 1: MetaGPT Design Stream
const useMetaGPTDesign = () => {
  const [events, setEvents] = useState([]);
  
  const startDesign = async (idea) => {
    const response = await fetch(`/api/metagpt/design-stream?idea=${encodeURIComponent(idea)}`);
    const reader = response.body.getReader();
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const event = JSON.parse(value);
      setEvents(prev => [...prev, event]);
      
      // Handle different event types
      switch(event.type) {
        case "design_thought":
          console.log(`${event.agent}: ${event.content}`);
          break;
        case "file_update":
          console.log(`Generated: ${event.filename}`);
          break;
        case "approval_required":
          // Show approval modal
          showApprovalModal(event);
          break;
      }
    }
  };
  
  return { startDesign, events };
};

// Example 2: MetaGPT Full Workflow
const useMetaGPTFull = () => {
  const [events, setEvents] = useState([]);
  
  const startFullWorkflow = async (idea) => {
    const response = await fetch(`/api/metagpt/full-stream?idea=${encodeURIComponent(idea)}`);
    const reader = response.body.getReader();
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const event = JSON.parse(value);
      setEvents(prev => [...prev, event]);
    }
  };
  
  return { startFullWorkflow, events };
};

// Example 3: Session Management
const useMetaGPTSessions = () => {
  const [sessions, setSessions] = useState([]);
  
  const loadSessions = async () => {
    const response = await fetch('/api/metagpt/sessions');
    const data = await response.json();
    setSessions(data.sessions);
  };
  
  const getSession = async (sessionId) => {
    const response = await fetch(`/api/metagpt/sessions/${sessionId}`);
    return response.json();
  };
  
  const deleteSession = async (sessionId) => {
    await fetch(`/api/metagpt/sessions/${sessionId}`, { method: 'DELETE' });
    await loadSessions();
  };
  
  return { sessions, loadSessions, getSession, deleteSession };
};
