/**
 * Dashboard toolbar for editing and managing layouts
 */

import { useState } from 'react';
import { useDashboardStore, widgetTypes } from '../../stores';
import type { WidgetType } from '../../types';

export function DashboardToolbar() {
  const {
    isEditing,
    setEditing,
    addWidget,
    savedLayouts,
    saveLayout,
    loadLayout,
    deleteLayout,
  } = useDashboardStore();

  const [showAddWidget, setShowAddWidget] = useState(false);
  const [showSaveDialog, setShowSaveDialog] = useState(false);
  const [showLoadDialog, setShowLoadDialog] = useState(false);
  const [layoutName, setLayoutName] = useState('');

  const handleSaveLayout = () => {
    if (layoutName.trim()) {
      saveLayout(layoutName.trim());
      setLayoutName('');
      setShowSaveDialog(false);
    }
  };

  const availableWidgets = Object.entries(widgetTypes) as [
    WidgetType,
    (typeof widgetTypes)[WidgetType]
  ][];

  return (
    <div className="bg-f1-gray border-b border-gray-700 px-4 py-2">
      <div className="flex items-center justify-between">
        {/* Left side - Edit controls */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => setEditing(!isEditing)}
            className={`px-3 py-1.5 rounded text-sm font-medium transition-colors ${
              isEditing
                ? 'bg-f1-red text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            {isEditing ? 'Done Editing' : 'Edit Dashboard'}
          </button>

          {isEditing && (
            <>
              <div className="relative">
                <button
                  onClick={() => setShowAddWidget(!showAddWidget)}
                  className="px-3 py-1.5 bg-gray-700 text-gray-300 rounded text-sm
                             hover:bg-gray-600 transition-colors"
                >
                  + Add Widget
                </button>

                {showAddWidget && (
                  <div className="absolute top-full left-0 mt-1 w-64 bg-f1-black border border-gray-700 rounded-lg shadow-xl z-50">
                    <div className="p-2 max-h-80 overflow-y-auto">
                      {availableWidgets.map(([type, info]) => (
                        <button
                          key={type}
                          onClick={() => {
                            addWidget(type);
                            setShowAddWidget(false);
                          }}
                          className="w-full text-left px-3 py-2 rounded hover:bg-gray-800 transition-colors"
                        >
                          <div className="text-sm text-white font-medium">
                            {info.name}
                          </div>
                          <div className="text-xs text-gray-400">
                            {info.description}
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>

        {/* Right side - Layout management */}
        <div className="flex items-center gap-2">
          {/* Save button */}
          <div className="relative">
            <button
              onClick={() => setShowSaveDialog(!showSaveDialog)}
              className="px-3 py-1.5 bg-gray-700 text-gray-300 rounded text-sm
                         hover:bg-gray-600 transition-colors"
            >
              Save Layout
            </button>

            {showSaveDialog && (
              <div className="absolute top-full right-0 mt-1 w-64 bg-f1-black border border-gray-700 rounded-lg shadow-xl z-50 p-3">
                <input
                  type="text"
                  value={layoutName}
                  onChange={(e) => setLayoutName(e.target.value)}
                  placeholder="Layout name..."
                  className="w-full bg-gray-800 text-white rounded px-3 py-2 text-sm mb-2
                             placeholder-gray-500 focus:outline-none focus:ring-1 focus:ring-f1-red"
                />
                <button
                  onClick={handleSaveLayout}
                  disabled={!layoutName.trim()}
                  className="w-full bg-f1-red text-white rounded py-1.5 text-sm font-medium
                             hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Save
                </button>
              </div>
            )}
          </div>

          {/* Load button */}
          <div className="relative">
            <button
              onClick={() => setShowLoadDialog(!showLoadDialog)}
              className="px-3 py-1.5 bg-gray-700 text-gray-300 rounded text-sm
                         hover:bg-gray-600 transition-colors"
            >
              Load Layout
            </button>

            {showLoadDialog && (
              <div className="absolute top-full right-0 mt-1 w-64 bg-f1-black border border-gray-700 rounded-lg shadow-xl z-50">
                <div className="p-2">
                  {savedLayouts.length === 0 ? (
                    <div className="text-sm text-gray-400 text-center py-4">
                      No saved layouts
                    </div>
                  ) : (
                    savedLayouts.map((layout) => (
                      <div
                        key={layout.id}
                        className="flex items-center justify-between px-3 py-2 rounded hover:bg-gray-800"
                      >
                        <button
                          onClick={() => {
                            loadLayout(layout.id);
                            setShowLoadDialog(false);
                          }}
                          className="text-sm text-white hover:text-f1-red transition-colors"
                        >
                          {layout.name}
                        </button>
                        <button
                          onClick={() => deleteLayout(layout.id)}
                          className="text-gray-500 hover:text-red-500 text-xs"
                        >
                          Delete
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Edit mode instructions */}
      {isEditing && (
        <div className="text-xs text-gray-400 mt-2">
          Drag widgets to reposition. Resize from corners. Click × to remove.
        </div>
      )}
    </div>
  );
}
