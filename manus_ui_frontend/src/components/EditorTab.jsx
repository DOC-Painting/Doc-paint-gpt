import Editor from '@monaco-editor/react';

export default function EditorTab({ file }) {
  const filename = file?.filename;
  const content = file?.content;
  return (
    <div className="h-full flex flex-col">
      <div className="flex-none bg-slate-800 px-4 py-2 text-sm text-slate-300 border-b border-slate-700">
        {filename || 'No file loaded'}
      </div>
      
      <div className="flex-1 overflow-hidden">
        <Editor
          height="100%"
          path={filename}
          value={content || '// Waiting for agent to create files...'}
          theme="vs-dark"
          options={{
            readOnly: true,
            minimap: { enabled: false },
            fontSize: 13,
            lineNumbers: 'on',
            scrollBeyondLastLine: false,
          }}
        />
      </div>
    </div>
  );
}
