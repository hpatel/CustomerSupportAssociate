/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from "react";
import TechSpecs from "./components/TechSpecs";
import KnowledgeAdmin from "./components/KnowledgeAdmin";

export default function App() {
  const [view, setView] = useState<'specs' | 'admin'>('specs');

  return (
    <div className="h-screen flex flex-col font-sans selection:bg-[#1a1a1a] selection:text-white relative">
      {/* Absolute floating dev toggle for our workspace */}
      <div className="absolute top-4 right-20 z-50 flex bg-white border border-[#1a1a1a] shadow-sm">
        <button 
          onClick={() => setView('specs')}
          className={`px-4 py-1.5 mono text-[10px] uppercase font-bold transition-colors ${view === 'specs' ? 'bg-[#1a1a1a] text-white' : 'hover:bg-gray-100'}`}
        >
          View Specs
        </button>
        <div className="w-px bg-[#1a1a1a]"></div>
        <button 
          onClick={() => setView('admin')}
          className={`px-4 py-1.5 mono text-[10px] uppercase font-bold transition-colors ${view === 'admin' ? 'bg-[#1a1a1a] text-white' : 'hover:bg-gray-100'}`}
        >
          Admin Dashboard
        </button>
      </div>

      <div className="flex-1 overflow-hidden">
        {view === 'specs' ? <TechSpecs /> : <KnowledgeAdmin />}
      </div>
    </div>
  );
}
