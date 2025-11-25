import React, { useState } from 'react';
import './SpecFilesViewer.css';

/**
 * SpecFilesViewer - GitHub Spec-Kit HITL Editor
 * 
 * Displays the 5 spec files (constitution, spec, plan, tasks, research) 
 * as editable markdown text areas for human review and approval.
 */
export default function SpecFilesViewer({
    specs,
    onSpecChange,
    onApprove,
    isBuilding = false
}) {
    const [activeFile, setActiveFile] = useState('spec');
    const [editedSpecs, setEditedSpecs] = useState(specs);

    if (!specs) {
        return null;
    }

    const files = [
        { key: 'constitution_md', label: '⚖️ Constitution', description: 'Non-negotiable guardrails' },
        { key: 'spec_md', label: '📋 Spec', description: 'User stories & requirements' },
        { key: 'plan_md', label: '🗺️ Plan', description: 'Implementation phases' },
        { key: 'tasks_md', label: '✅ Tasks', description: 'Execution checklist' },
        { key: 'research_md', label: '🔬 Research', description: 'Findings & citations' },
        { key: 'requirements_txt', label: '📦 Requirements', description: 'Dependencies' }
    ];

    const handleFileChange = (key, value) => {
        const updated = { ...editedSpecs, [key]: value };
        setEditedSpecs(updated);
        if (onSpecChange) {
            onSpecChange(updated);
        }
    };

    const handleReset = () => {
        setEditedSpecs(specs);
        if (onSpecChange) {
            onSpecChange(specs);
        }
    };

    const handleApprove = () => {
        if (onApprove && !isBuilding) {
            onApprove(editedSpecs);
        }
    };

    const activeFileData = files.find(f => f.key === activeFile);
    const content = editedSpecs[activeFile] || '';
    const hasChanges = JSON.stringify(editedSpecs) !== JSON.stringify(specs);

    return (
        <div className="spec-files-viewer">
            {/* Header */}
            <div className="spec-header">
                <div className="spec-title">
                    <h2>📋 Specification Review</h2>
                    <span className="spec-subtitle">Review and edit before build</span>
                </div>
                {hasChanges && (
                    <span className="badge badge-warning">
                        ⚠ Unsaved Changes
                    </span>
                )}
            </div>

            {/* File Tabs */}
            <div className="spec-tabs">
                {files.map(file => (
                    <button
                        key={file.key}
                        className={`tab ${activeFile === file.key ? 'tab-active' : ''}`}
                        onClick={() => setActiveFile(file.key)}
                    >
                        {file.label}
                    </button>
                ))}
            </div>

            {/* File Editor */}
            <div className="spec-content">
                <div className="editor-block">
                    <div className="editor-header">
                        <h3>{activeFileData?.label}</h3>
                        <span className="editor-hint">{activeFileData?.description}</span>
                    </div>
                    <textarea
                        className="spec-editor"
                        value={content}
                        onChange={(e) => handleFileChange(activeFile, e.target.value)}
                        placeholder={`Edit ${activeFileData?.label}...`}
                        rows={25}
                        spellCheck="false"
                    />
                    <div className="editor-footer">
                        <span className="char-count">{content.length} characters</span>
                    </div>
                </div>
            </div>

            {/* Control Buttons */}
            <div className="spec-controls">
                <button
                    className="btn-secondary"
                    onClick={handleReset}
                    disabled={!hasChanges || isBuilding}
                >
                    ↻ Reset to Original
                </button>
                <button
                    className="btn-primary"
                    onClick={handleApprove}
                    disabled={isBuilding}
                >
                    {isBuilding ? '🚀 Building...' : '🚀 Approve & Build'}
                </button>
            </div>
        </div>
    );
}
