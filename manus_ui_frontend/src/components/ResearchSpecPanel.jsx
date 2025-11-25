import React, { useState } from 'react';
import './ResearchSpecPanel.css';

/**
 * ResearchSpecPanel - Human-in-the-loop research spec editor
 * 
 * Displays the structured synthesis result from research and allows
 * the user to review, edit, and approve before handing off to the build agent.
 */
export default function ResearchSpecPanel({ 
  researchSpec, 
  editedSpec, 
  onSpecChange, 
  onReset, 
  onBuildSubmit 
}) {
  const [activeTab, setActiveTab] = useState('overview');

  if (!editedSpec) {
    return null;
  }

  const metadata = editedSpec.metadata || {};
  const buildPlan = editedSpec.build_plan || [];
  const keyConcepts = editedSpec.key_concepts || [];
  const toolRecommendations = editedSpec.tool_recommendations || [];
  const keyFailures = editedSpec.key_failures_to_avoid || [];
  const overviewNarrative = editedSpec.overview_narrative || '';

  // Check if we have sufficient evidence for build
  const isSufficient = metadata.is_sufficient || false;
  const evidenceCount = metadata.evidence_count || 0;

  // Handlers for editing
  const updateNarrative = (newNarrative) => {
    onSpecChange({
      ...editedSpec,
      overview_narrative: newNarrative
    });
  };

  const updateKeyConcept = (index, field, value) => {
    const updated = [...keyConcepts];
    updated[index] = { ...updated[index], [field]: value };
    onSpecChange({ ...editedSpec, key_concepts: updated });
  };

  const addKeyConcept = () => {
    const newConcept = {
      term: 'New Concept',
      definition: 'Add definition here',
      importance: 'medium'
    };
    onSpecChange({
      ...editedSpec,
      key_concepts: [...keyConcepts, newConcept]
    });
  };

  const removeKeyConcept = (index) => {
    const updated = keyConcepts.filter((_, i) => i !== index);
    onSpecChange({ ...editedSpec, key_concepts: updated });
  };

  const updateBuildStep = (index, field, value) => {
    const updated = [...buildPlan];
    updated[index] = { ...updated[index], [field]: value };
    onSpecChange({ ...editedSpec, build_plan: updated });
  };

  const addBuildStep = () => {
    const newStep = {
      step_number: buildPlan.length + 1,
      action: 'New build step',
      rationale: 'Add rationale here',
      validation_criteria: '',
      estimated_complexity: 'medium'
    };
    onSpecChange({
      ...editedSpec,
      build_plan: [...buildPlan, newStep]
    });
  };

  const removeBuildStep = (index) => {
    const updated = buildPlan.filter((_, i) => i !== index);
    // Renumber remaining steps
    updated.forEach((step, i) => {
      step.step_number = i + 1;
    });
    onSpecChange({ ...editedSpec, build_plan: updated });
  };

  const moveBuildStep = (index, direction) => {
    if (
      (direction === 'up' && index === 0) ||
      (direction === 'down' && index === buildPlan.length - 1)
    ) {
      return;
    }

    const updated = [...buildPlan];
    const targetIndex = direction === 'up' ? index - 1 : index + 1;
    [updated[index], updated[targetIndex]] = [updated[targetIndex], updated[index]];
    
    // Renumber
    updated.forEach((step, i) => {
      step.step_number = i + 1;
    });
    
    onSpecChange({ ...editedSpec, build_plan: updated });
  };

  const updateToolRec = (index, field, value) => {
    const updated = [...toolRecommendations];
    updated[index] = { ...updated[index], [field]: value };
    onSpecChange({ ...editedSpec, tool_recommendations: updated });
  };

  const addToolRec = () => {
    const newTool = {
      tool_name: 'New Tool',
      purpose: 'Add purpose here',
      priority: 'medium'
    };
    onSpecChange({
      ...editedSpec,
      tool_recommendations: [...toolRecommendations, newTool]
    });
  };

  const removeToolRec = (index) => {
    const updated = toolRecommendations.filter((_, i) => i !== index);
    onSpecChange({ ...editedSpec, tool_recommendations: updated });
  };

  return (
    <div className="research-spec-panel">
      {/* Top Bar - Metadata */}
      <div className="spec-header">
        <div className="spec-title">
          <h2>📋 Research Specification</h2>
          <span className="spec-subtitle">Review and edit before build</span>
        </div>
        <div className="spec-badges">
          <span className={`badge ${isSufficient ? 'badge-success' : 'badge-warning'}`}>
            {isSufficient ? '✓ Sufficient Evidence' : '⚠ Partial Evidence'}
          </span>
          <span className="badge badge-info">
            📚 {evidenceCount} Evidence Items
          </span>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="spec-tabs">
        <button
          className={`tab ${activeTab === 'overview' ? 'tab-active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          📖 Overview & Concepts
        </button>
        <button
          className={`tab ${activeTab === 'build' ? 'tab-active' : ''}`}
          onClick={() => setActiveTab('build')}
        >
          🔨 Build Plan & Tools
        </button>
      </div>

      {/* Content Area */}
      <div className="spec-content">
        {activeTab === 'overview' && (
          <div className="spec-section">
            {/* Narrative Editor */}
            <div className="editor-block">
              <div className="editor-header">
                <h3>Overview Narrative</h3>
                <span className="editor-hint">High-level summary of research findings</span>
              </div>
              <textarea
                className="narrative-editor"
                value={overviewNarrative}
                onChange={(e) => updateNarrative(e.target.value)}
                placeholder="No narrative generated yet. Add a summary of the research findings..."
                rows={8}
              />
            </div>

            {/* Key Concepts */}
            <div className="editor-block">
              <div className="editor-header">
                <h3>Key Concepts</h3>
                <button className="btn-add" onClick={addKeyConcept}>
                  + Add Concept
                </button>
              </div>
              {keyConcepts.length === 0 ? (
                <div className="empty-state">
                  No key concepts defined yet. Click "+ Add Concept" to start.
                </div>
              ) : (
                <div className="concepts-list">
                  {keyConcepts.map((concept, index) => (
                    <div key={index} className="concept-card">
                      <div className="concept-header">
                        <input
                          type="text"
                          className="concept-term"
                          value={concept.term}
                          onChange={(e) => updateKeyConcept(index, 'term', e.target.value)}
                          placeholder="Concept term"
                        />
                        <select
                          className="concept-importance"
                          value={concept.importance || 'medium'}
                          onChange={(e) => updateKeyConcept(index, 'importance', e.target.value)}
                        >
                          <option value="critical">🔴 Critical</option>
                          <option value="high">🟠 High</option>
                          <option value="medium">🟡 Medium</option>
                          <option value="low">🟢 Low</option>
                        </select>
                        <button
                          className="btn-remove"
                          onClick={() => removeKeyConcept(index)}
                          title="Remove concept"
                        >
                          ✕
                        </button>
                      </div>
                      <textarea
                        className="concept-definition"
                        value={concept.definition}
                        onChange={(e) => updateKeyConcept(index, 'definition', e.target.value)}
                        placeholder="Definition or explanation"
                        rows={2}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {activeTab === 'build' && (
          <div className="spec-section">
            {/* Build Plan */}
            <div className="editor-block">
              <div className="editor-header">
                <h3>Build Plan</h3>
                <button className="btn-add" onClick={addBuildStep}>
                  + Add Step
                </button>
              </div>
              {buildPlan.length === 0 ? (
                <div className="empty-state">
                  No build steps defined yet. Click "+ Add Step" to create a plan.
                </div>
              ) : (
                <div className="build-steps-list">
                  {buildPlan.map((step, index) => (
                    <div key={index} className="build-step-card">
                      <div className="step-controls">
                        <span className="step-number">{step.step_number}</span>
                        <div className="step-buttons">
                          <button
                            className="btn-move"
                            onClick={() => moveBuildStep(index, 'up')}
                            disabled={index === 0}
                            title="Move up"
                          >
                            ↑
                          </button>
                          <button
                            className="btn-move"
                            onClick={() => moveBuildStep(index, 'down')}
                            disabled={index === buildPlan.length - 1}
                            title="Move down"
                          >
                            ↓
                          </button>
                          <button
                            className="btn-remove"
                            onClick={() => removeBuildStep(index)}
                            title="Remove step"
                          >
                            ✕
                          </button>
                        </div>
                      </div>
                      <input
                        type="text"
                        className="step-action"
                        value={step.action}
                        onChange={(e) => updateBuildStep(index, 'action', e.target.value)}
                        placeholder="Build action"
                      />
                      <textarea
                        className="step-rationale"
                        value={step.rationale}
                        onChange={(e) => updateBuildStep(index, 'rationale', e.target.value)}
                        placeholder="Rationale for this step"
                        rows={2}
                      />
                      <div className="step-meta">
                        <select
                          className="step-complexity"
                          value={step.estimated_complexity || 'medium'}
                          onChange={(e) => updateBuildStep(index, 'estimated_complexity', e.target.value)}
                        >
                          <option value="trivial">Trivial</option>
                          <option value="low">Low</option>
                          <option value="medium">Medium</option>
                          <option value="high">High</option>
                          <option value="very_high">Very High</option>
                        </select>
                        <input
                          type="text"
                          className="step-validation"
                          value={step.validation_criteria || ''}
                          onChange={(e) => updateBuildStep(index, 'validation_criteria', e.target.value)}
                          placeholder="Validation criteria (optional)"
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Tool Recommendations */}
            <div className="editor-block">
              <div className="editor-header">
                <h3>Recommended Tools</h3>
                <button className="btn-add" onClick={addToolRec}>
                  + Add Tool
                </button>
              </div>
              {toolRecommendations.length === 0 ? (
                <div className="empty-state">
                  No tools recommended yet. Click "+ Add Tool" to suggest tools.
                </div>
              ) : (
                <div className="tools-list">
                  {toolRecommendations.map((tool, index) => (
                    <div key={index} className="tool-card">
                      <div className="tool-header">
                        <input
                          type="text"
                          className="tool-name"
                          value={tool.tool_name}
                          onChange={(e) => updateToolRec(index, 'tool_name', e.target.value)}
                          placeholder="Tool name"
                        />
                        <select
                          className="tool-priority"
                          value={tool.priority || 'medium'}
                          onChange={(e) => updateToolRec(index, 'priority', e.target.value)}
                        >
                          <option value="critical">Critical</option>
                          <option value="high">High</option>
                          <option value="medium">Medium</option>
                          <option value="low">Low</option>
                        </select>
                        <button
                          className="btn-remove"
                          onClick={() => removeToolRec(index)}
                          title="Remove tool"
                        >
                          ✕
                        </button>
                      </div>
                      <textarea
                        className="tool-purpose"
                        value={tool.purpose}
                        onChange={(e) => updateToolRec(index, 'purpose', e.target.value)}
                        placeholder="Purpose and rationale for this tool"
                        rows={2}
                      />
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Key Failures to Avoid */}
            {keyFailures.length > 0 && (
              <div className="editor-block">
                <div className="editor-header">
                  <h3>⚠️ Key Failures to Avoid</h3>
                </div>
                <ul className="failures-list">
                  {keyFailures.map((failure, index) => (
                    <li key={index}>{failure}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Control Buttons */}
      <div className="spec-controls">
        <button className="btn-secondary" onClick={onReset}>
          ↻ Reset to Research Draft
        </button>
        <button className="btn-primary" onClick={() => onBuildSubmit(editedSpec)}>
          🚀 Build This
        </button>
      </div>
    </div>
  );
}
