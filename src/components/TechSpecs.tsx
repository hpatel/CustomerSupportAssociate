import React, { useState } from 'react';
import { 
  BookOpen, 
  Layers, 
  CheckCircle, 
  Database, 
  HelpCircle, 
  Menu,
  MessageSquare,
  ShieldAlert,
  Settings,
  Workflow,
  Server,
  Download,
  Calendar
} from 'lucide-react';

const SECTIONS = [
  {
    id: 'executive-summary',
    title: 'Executive Summary',
    icon: <BookOpen className="w-5 h-5" />,
  },
  {
    id: 'core-capabilities',
    title: 'Core MVP Capabilities',
    icon: <CheckCircle className="w-5 h-5" />,
  },
  {
    id: 'architecture',
    title: 'System Architecture',
    icon: <Layers className="w-5 h-5" />,
  },
  {
    id: 'tech-stack',
    title: 'Technology Stack',
    icon: <Server className="w-5 h-5" />,
  },
  {
    id: 'data-schema',
    title: 'Data Models',
    icon: <Database className="w-5 h-5" />,
  },
  {
    id: 'arch-decisions',
    title: 'Finalized Decisions',
    icon: <CheckCircle className="w-5 h-5" />,
  },
  {
    id: 'implementation-plan',
    title: 'Implementation Plan',
    icon: <Calendar className="w-5 h-5" />,
  }
];

export default function TechSpecs() {
  const [activeSection, setActiveSection] = useState(SECTIONS[0].id);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);

  const handleDownload = () => {
    const markdownContent = `# Technical Specifications: Customer Support Automation Agent (MVP)

## 1. Executive Summary
This document outlines the Minimum Viable Product (MVP) technical specifications for a Customer Support Automation Agent. The system is designed to significantly reduce customer support costs by autonomously ingesting, classifying, and resolving tier-1 and tier-2 customer support tickets.

## 2. Integration Flow & Platform Separation
- **Ingestion (Input):** Gmail/IMAP serves strictly for pulling incoming customer requests.
- **Execution & Tracking (Output):** Salesforce and Zendesk integration serves strictly for execution tracking and executing specific actions (e.g., issuing refunds, checking status, updating tickets).
- **External Action APIs:** Stripe (Refunds), Shopify (Order Status), Custom API (Subscription updates).

## 3. Core MVP Capabilities
1. **Ticket Intake & Understanding:** Identify User ID, Intent (e.g., Refund, IT Issue), Priority, and Urgency from inbound emails.
2. **Knowledge-Based Responses (RAG):**
   - **Phase 1 (MVP):** Simple Admin UI for manual drag-and-drop ingestion of PDFs and Markdown files.
   - **Phase 2 (Future):** Built-in automated scrapers for live Zendesk Help Centers and Salesforce repositories.
   - System uses ingested context docs to produce highly specific, context-aware responses (no generic replies).
3. **Ticket Classification:** Auto-label tickets (Billing, Technical, Refund, General) and route them appropriately.
4. **Action Execution (Primary Differentiator):** Process direct Stripe refunds, fetch Shopify order status, and modify/upgrade user subscriptions.
5. **Guardrails, Scoring & Autonomy:**
   - Agent fetches context documents at initialization to establish strict action approval boundaries.
   - Agent acts *autonomously* based exclusively on the provided context docs.
   - Only escalates to a human agent if LLM confidence is assessed as low for a given decision or requested action.

## 4. Technology Stack
- **Backend Services & API:** Python (FastAPI) Containerized via Docker
- **Agent Orchestration:** LangGraph (State machine & tool routing control)
- **Message Queue:** Redis / RabbitMQ (for webhook and email queuing)
- **LLM Engine:** GPT-4 Class or Gemini (Abstracted via LiteLLM/LangChain for swappability)
- **Vector Database (RAG):** Pinecone
- **Primary Relational Database:** PostgreSQL (Abstracted via Repository Pattern for swappability)
- **Frontend Dashboard / Admin UI:** React.js / Tailwind CSS (Dockerized)
- **Secrets Management:** Google Secret Manager (with environment-based configurable paths)

## 5. System Architecture & Orchestration Flow

\`\`\`text
[Input] Gmail/IMAP Polling
       │
       ▼
[Ingestion Service] (FastAPI + Queue)
       │
       ▼
[Agent Orchestrator] (LangGraph in Python)
       ├── 1. Intent Classifier (LLM router)
       ├── 2. RAG Engine (Retrieve rules + FAQs from Vector DB)
       ├── 3. Action Executor (Stateless API Tooling: Stripe, Shopify, Zendesk, Salesforce)
       └── 4. Confidence Evaluator
       │
       ▼
[Decision Layer]
       ├── Auto-resolve & Execute (High Confidence & Within Context Boundaries)
       ├── Draft response only (Medium Confidence)
       └── Escalate to Human (Low Confidence)
       │
       ▼
[Output Layer]
       ├── Dispatch Email Reply via SMTP/API
       └── Update/Log Ticket in Zendesk or Salesforce
\`\`\`

## 6. Data Models (PostgreSQL)

- **tickets:** \`id\` (UUID, PK), \`user_id\` (UUID, FK), \`source\` (ENUM), \`intent\` (VARCHAR), \`status\` (ENUM), \`confidence_score\` (DECIMAL), \`created_at\` (TIMESTAMP)
- **users:** \`id\` (UUID, PK), \`email\` (VARCHAR), \`external_crm_id\` (VARCHAR), \`created_at\` (TIMESTAMP)
- **conversations:** \`id\` (UUID, PK), \`ticket_id\` (UUID, FK), \`sender\` (ENUM), \`content\` (TEXT), \`timestamp\` (TIMESTAMP)
- **actions_log:** \`id\` (UUID, PK), \`ticket_id\` (UUID, FK), \`action_type\` (VARCHAR), \`payload\` (JSONB), \`status\` (ENUM), \`timestamp\` (TIMESTAMP)

## 7. Implementation Plan (Phased Delivery)

### Phase 1: Foundation & Infrastructure (Weeks 1-2)
- Scaffold Dockerized Python (FastAPI) project & establish strict linting/typing.
- Setup config system using .env and Google Secret Manager integration.
- Design DB Repository Pattern (SQLAlchemy) to ensure swappability.
- Initialize connection to Vector DB (Pinecone).
- Scaffold Dockerized React.js & Tailwind frontend repository.

### Phase 2: Intake & Knowledge Management (Weeks 3-4)
- Build IMAP/Gmail polling service to drop inbound emails into Message Queue.
- Build React Admin UI for manual Drag-and-Drop file ingestion (PDF/Markdown).
- Create chunking & embedding pipeline; upsert documentation into Pinecone.

### Phase 3: Classification & Orchestration (Weeks 5-6)
- Setup LangGraph state machine structure.
- Implement abstract LLM Intent Classifier (ensure LLM swappability).
- Wire in RAG Engine retrieval node to fetch context rules BEFORE generating actions.

### Phase 4: Action Tools & Guardrails (Weeks 7-8)
- Build out stateless API tooling for Stripe (Refunds) & Shopify (Status Check).
- Implement output tracking into Zendesk & Salesforce CRM endpoints.
- Develop the Confidence Evaluator (gatekeeper): Auto-Resolve vs. Draft vs. Escalate based strictly on context bounds.

### Phase 5: Output & Comprehensive Testing (Week 9)
- Implement email dispatch via SMTP API to respond to customer.
- Exhaustive unit test coverage, mock external APIs, and threshold tuning.
- End-to-End simulation testing across all Dockerized containers.
`;
    const blob = new Blob([markdownContent], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'SUPPORT_AGENT_SPEC_MVP.md';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const renderContent = () => {
    switch (activeSection) {
      case 'executive-summary':
        return (
          <div className="space-y-6 animate-in fade-in duration-500 relative">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 01</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Executive Summary</h2>
              <p className="mt-4 text-sm leading-relaxed opacity-80 text-justify">
                This document outlines the Minimum Viable Product (MVP) technical specifications for a Customer Support Automation Agent. The system is designed to significantly reduce customer support costs by autonomously ingesting, classifying, and resolving tier-1 and tier-2 customer support tickets. 
              </p>
            </div>
            <div className="bg-white border border-[#1a1a1a] p-6 mt-8">
              <div className="line-accent mt-0 mb-4"></div>
              <h3 className="text-xl font-bold mb-4 serif italic flex items-center">
                <Workflow className="w-5 h-5 mr-2"/> High-Level Objectives
              </h3>
              <ul className="space-y-3 text-sm opacity-90 font-mono">
                <li className="flex items-start">
                  <span className="mr-3 opacity-50 block mt-0.5">01/</span>
                  Integrate with established CRM platforms (Salesforce, Zendesk) alongside raw email (IMAP/Gmail) and chat widgets.
                </li>
                <li className="flex items-start">
                  <span className="mr-3 opacity-50 block mt-0.5">02/</span>
                  Provide Knowledge-Based Responses (RAG) by retrieving data from existing help docs and FAQs.
                </li>
                <li className="flex items-start">
                  <span className="mr-3 opacity-50 block mt-0.5">03/</span>
                  Execute explicit actions such as querying missing orders or processing refunds directly through third-party APIs like Stripe and Shopify.
                </li>
              </ul>
            </div>
          </div>
        );

      case 'core-capabilities':
        return (
          <div className="space-y-8 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 02</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Core MVP Capabilities</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">The primary features forming the backbone of the agent.</p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              <div className="bg-white border border-[#1a1a1a] p-5 relative">
                <div className="absolute top-0 left-0 bg-[#1a1a1a] text-white mono px-2 py-0.5 text-[9px] -translate-y-1/2 ml-4">CAPABILITY 1</div>
                <h3 className="font-bold text-lg flex items-center mb-4 serif italic mt-2">
                  <MessageSquare className="w-4 h-4 mr-2"/> Ticket Intake & Understanding
                </h3>
                <ul className="text-sm space-y-2 opacity-80 border-t border-[#1a1a1a] pt-4">
                  <li><strong>Channels:</strong> Email (IMAP/Gmail), Chat Widget, Zendesk/Salesforce Webhooks.</li>
                  <li><strong>Extraction:</strong> Identify User ID, Intent (e.g., Refund, IT Issue), Priority/Urgency.</li>
                </ul>
              </div>

              <div className="bg-white border border-[#1a1a1a] p-5 relative">
                <div className="absolute top-0 left-0 bg-[#1a1a1a] text-white mono px-2 py-0.5 text-[9px] -translate-y-1/2 ml-4">CAPABILITY 2</div>
                <h3 className="font-bold text-lg flex items-center mb-4 serif italic mt-2">
                  <Database className="w-4 h-4 mr-2"/> Knowledge Responses (RAG)
                </h3>
                <ul className="text-sm space-y-2 opacity-80 border-t border-[#1a1a1a] pt-4">
                  <li>Simple Admin UI for drag-and-drop ingestion of PDFs and Markdown files.</li>
                  <li>Informs contextual, specific responses.</li>
                  <li><em>Future: Built-in scraper for Zendesk Help Center and Salesforce.</em></li>
                </ul>
              </div>

              <div className="bg-white border border-[#1a1a1a] p-5 relative">
                <div className="absolute top-0 left-0 bg-[#1a1a1a] text-white mono px-2 py-0.5 text-[9px] -translate-y-1/2 ml-4">CAPABILITY 3</div>
                <h3 className="font-bold text-lg flex items-center mb-4 serif italic mt-2">
                  <Settings className="w-4 h-4 mr-2"/> Ticket Classification
                </h3>
                <ul className="text-sm space-y-2 opacity-80 border-t border-[#1a1a1a] pt-4">
                  <li><strong>Tags:</strong> Billing, Technical, Refund, General inquiries.</li>
                  <li><strong>Gateway:</strong> Decide between Auto-Resolve, Draft Only, or Human Escalate.</li>
                </ul>
              </div>

              <div className="bg-[#1a1a1a] text-white border border-[#1a1a1a] p-5 relative">
                <div className="absolute top-0 left-0 bg-white text-[#1a1a1a] mono px-2 py-0.5 text-[9px] -translate-y-1/2 ml-4 border border-[#1a1a1a]">CAPABILITY 4 (KEY)</div>
                <h3 className="font-bold text-lg flex items-center mb-4 serif italic mt-2">
                  <Workflow className="w-4 h-4 mr-2"/> Action Execution
                </h3>
                <ul className="text-sm space-y-2 opacity-90 border-t border-white/20 pt-4 mono">
                  <li>&gt; Process direct Stripe refunds.</li>
                  <li>&gt; Fetch Shopify order status.</li>
                  <li>&gt; Modify user subscriptions.</li>
                </ul>
              </div>
              
              <div className="bg-white border border-[#1a1a1a] p-5 relative">
                <div className="absolute top-0 left-0 bg-[#1a1a1a] text-white mono px-2 py-0.5 text-[9px] -translate-y-1/2 ml-4">CAPABILITY 5</div>
                <h3 className="font-bold text-lg flex items-center mb-4 serif italic mt-2">
                  <ShieldAlert className="w-4 h-4 mr-2"/> Guardrails & Scoring
                </h3>
                <ul className="text-sm space-y-2 opacity-80 border-t border-[#1a1a1a] pt-4">
                  <li>Acts on its own making decisions based on fetched context.</li>
                  <li>Only escalates to human if LLM confidence is low for requested action.</li>
                </ul>
              </div>
            </div>
          </div>
        );

      case 'architecture':
        return (
          <div className="space-y-6 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 03</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">System Architecture</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">The high-level data flow and modular orchestration pipeline.</p>
            </div>
            
            <div className="bg-white border border-[#1a1a1a] p-6 font-mono text-[11px] text-[#1a1a1a] overflow-x-auto whitespace-pre">
{`[Input Channels] (Email / CRM Webhooks)
       │
       ▼
[Ingestion Service] (FastAPI / Node.js + message queue)
       │
       ▼
[Agent Orchestrator] (LangGraph / State Machine)
       ├── 1. Intent Classifier (LLM router)
       ├── 2. RAG Engine (Vector DB retrieval)
       ├── 3. Action Executor (Stateless API Tooling)
       └── 4. Confidence Evaluator
       │
       ▼
[Decision Layer]
       ├── Auto-resolve (Confidence > 0.85 & safe)
       ├── Draft response (Confidence > 0.6)
       └── Escalate to Human (Confidence < 0.6)
       │
       ▼
[Output Layer]
       ├── Dispatch Email/Message
       └── Update Zendesk/Salesforce Ticket
       │
       ▼
[Storage & Metrics Dashboard]`}
            </div>
          </div>
        );

      case 'tech-stack':
        return (
          <div className="space-y-6 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 04</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Technology Stack</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">Proposed modular stack for rapid MVP iteration and future scalability.</p>
            </div>
            
            <div className="overflow-hidden bg-white border border-[#1a1a1a]">
              <table className="min-w-full divide-y divide-[#1a1a1a] text-left">
                <thead className="bg-[#1a1a1a] text-white">
                  <tr>
                    <th className="px-6 py-3 mono uppercase">Layer</th>
                    <th className="px-6 py-3 mono uppercase">Recommended Tech</th>
                    <th className="px-6 py-3 mono uppercase">Alternative / Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#1a1a1a] text-sm">
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">Backend / Ingestion</td>
                    <td className="px-6 py-4 mono">Python (FastAPI)</td>
                    <td className="px-6 py-4 opacity-80">Backed by Redis/RabbitMQ queue.</td>
                  </tr>
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">Orchestration</td>
                    <td className="px-6 py-4 mono">LangGraph</td>
                    <td className="px-6 py-4 opacity-80">Agent state & cycling control.</td>
                  </tr>
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">LLM Engine</td>
                    <td className="px-6 py-4 mono">GPT-4 / Gemini (Abstracted)</td>
                    <td className="px-6 py-4 opacity-80">Wrapped via LiteLLM/LangChain for swappability.</td>
                  </tr>
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">Vector DB (RAG)</td>
                    <td className="px-6 py-4 mono">Pinecone</td>
                    <td className="px-6 py-4 opacity-80">OpenAI/Google embeddings.</td>
                  </tr>
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">Primary Database</td>
                    <td className="px-6 py-4 mono">PostgreSQL (Abstracted)</td>
                    <td className="px-6 py-4 opacity-80">Repository Pattern ensures DB swappability.</td>
                  </tr>
                  <tr>
                    <td className="px-6 py-4 font-bold serif italic">Infrastructure & Dash</td>
                    <td className="px-6 py-4 mono">Docker / GCP Secrets</td>
                    <td className="px-6 py-4 opacity-80">Containerized React & configurable environments.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        );

      case 'data-schema':
        return (
          <div className="space-y-6 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 05</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Data Models</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">Initial MVP structure for the PostgreSQL relational database.</p>
            </div>
            
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mt-8">
              <div className="bg-[#1a1a1a] border border-[#1a1a1a] p-5 font-mono text-[11px] text-white overflow-x-auto relative">
                <div className="absolute top-0 right-0 bg-white text-[#1a1a1a] px-2 py-1 border-b border-l border-[#1a1a1a]">SCHEMA_01</div>
                <div className="opacity-50 mb-3 border-b border-white/20 pb-2">TABLE: tickets</div>
                <div>id: UUID (PK)</div>
                <div>user_id: UUID (FK)</div>
                <div>source: ENUM ('email', 'zendesk', 'salesforce')</div>
                <div>intent: VARCHAR</div>
                <div>status: ENUM ('open', 'drafted', 'resolved', 'escalated')</div>
                <div>confidence_score: DECIMAL</div>
                <div>created_at: TIMESTAMP</div>
              </div>
              
              <div className="bg-[#1a1a1a] border border-[#1a1a1a] p-5 font-mono text-[11px] text-white overflow-x-auto relative">
                <div className="absolute top-0 right-0 bg-white text-[#1a1a1a] px-2 py-1 border-b border-l border-[#1a1a1a]">SCHEMA_02</div>
                <div className="opacity-50 mb-3 border-b border-white/20 pb-2">TABLE: users</div>
                <div>id: UUID (PK)</div>
                <div>email: VARCHAR (Unique)</div>
                <div>external_crm_id: VARCHAR</div>
                <div>created_at: TIMESTAMP</div>
              </div>

              <div className="bg-[#1a1a1a] border border-[#1a1a1a] p-5 font-mono text-[11px] text-white overflow-x-auto relative">
                <div className="absolute top-0 right-0 bg-white text-[#1a1a1a] px-2 py-1 border-b border-l border-[#1a1a1a]">SCHEMA_03</div>
                <div className="opacity-50 mb-3 border-b border-white/20 pb-2">TABLE: conversations</div>
                <div>id: UUID (PK)</div>
                <div>ticket_id: UUID (FK)</div>
                <div>sender: ENUM ('user', 'agent', 'human')</div>
                <div>content: TEXT</div>
                <div>timestamp: TIMESTAMP</div>
              </div>

              <div className="bg-[#1a1a1a] border border-[#1a1a1a] p-5 font-mono text-[11px] text-white overflow-x-auto relative">
                <div className="absolute top-0 right-0 bg-white text-[#1a1a1a] px-2 py-1 border-b border-l border-[#1a1a1a]">SCHEMA_04</div>
                <div className="opacity-50 mb-3 border-b border-white/20 pb-2">TABLE: actions_log</div>
                <div>id: UUID (PK)</div>
                <div>ticket_id: UUID (FK)</div>
                <div>action_type: VARCHAR (e.g., 'stripe_refund')</div>
                <div>payload: JSONB</div>
                <div>status: ENUM ('success', 'failed')</div>
                <div>timestamp: TIMESTAMP</div>
              </div>
            </div>
          </div>
        );

      case 'arch-decisions':
        return (
          <div className="space-y-6 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 06</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Finalized Constraints</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">Confirmed architecture decisions based on stakeholder review.</p>
            </div>
            
            <div className="space-y-6">
              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_01</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Integration Flow Separation</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; Gmail/IMAP serves strictly for pulling incoming customer requests (Ingestion).<br/><br/>
                  &gt; Salesforce and Zendesk integration serves strictly for execution tracking and executing specific actions (e.g., issuing refunds, checking status).
                </p>
              </div>

              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_02</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Autonomy & Constraints</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; Agent fetches context docs at initialization to establish action approval boundaries.<br/><br/>
                  &gt; Agent will act autonomously based exclusively on provided context, escalating to a human solely upon detecting low decision confidence.
                </p>
              </div>

              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_03</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Backend Standardization</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; The entire backend system (Ingestion, Action Execution, Orchestration via LangGraph) will be written in Python.
                </p>
              </div>

              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_04</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Knowledge Acquisition Map</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; Phase 1 MVP: Manual, simple Admin UI for drag-and-drop loading of PDF and Markdown documentation.<br/><br/>
                  &gt; Phase 2 Future: Development of automated scrapers for live Zendesk Help Centers and Salesforce repositories.
                </p>
              </div>

              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_05</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Portability & Containerization</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; All application components MUST be fully containerized using Docker.<br/><br/>
                  &gt; Strong architectural abstractions (e.g., Repository Pattern, LLM wrappers) must be utilized so databases and LLM models can be freely swapped without business-logic regressions.
                </p>
              </div>

              <div className="border border-[#1a1a1a] bg-white p-6 relative">
                <div className="absolute top-0 right-0 mono text-[9px] border-b border-l border-[#1a1a1a] p-1 bg-[#f9f9f7]">DECISION_06</div>
                <h3 className="text-xl font-bold mb-2 serif italic">Secrets, Configs & Testing</h3>
                <div className="line-accent"></div>
                <p className="text-sm opacity-80 text-justify mt-3 font-mono">
                  &gt; Manage environments via .env configs, but fetch sensitive variables dynamically from a configurable Google Secret Manager path.<br/><br/>
                  &gt; Mandatory exhaustive testing regimen (Unit, Integration, E2E) across all testable orchestration paths and tooling.
                </p>
              </div>
            </div>
          </div>
        );

      case 'implementation-plan':
        return (
          <div className="space-y-6 animate-in fade-in duration-500">
            <div>
              <h2 className="text-xs mono uppercase tracking-widest mb-4 opacity-50">Section 07</h2>
              <h2 className="text-4xl font-bold tracking-tight uppercase italic serif mb-6">Execution Plan</h2>
              <p className="mt-2 text-sm opacity-80 text-justify">Suggested phased blueprint for rapid MVP delivery suitable for an AI engineering assist team (e.g. Gemini Code Assist).</p>
            </div>
            
            <div className="grid grid-cols-1 gap-6 relative">
              <div className="absolute left-4 top-4 bottom-4 w-px bg-[#1a1a1a] opacity-20 hidden md:block"></div>

              {[
                { phase: 1, title: 'Foundation & Infrastructure', weeks: 'W1-2', tasks: ['Scaffold Dockerized Python (FastAPI) project & strict typing.', 'Setup configs via .env and Google Secret Manager.', 'Design DB Repository Pattern to ensure database swappability.', 'Scaffold Dockerized React.js & Tailwind repo.'] },
                { phase: 2, title: 'Intake & Knowledge Management', weeks: 'W3-4', tasks: ['Build IMAP/Gmail polling service to drop inbound emails into MQ.', 'Build React Admin UI for manual Drag-and-Drop file ingestion.', 'Create chunking & embedding pipeline; upsert to Pinecone.'] },
                { phase: 3, title: 'Classification & Orchestration', weeks: 'W5-6', tasks: ['Setup LangGraph state machine structure.', 'Implement abstract LLM Intent Classifier (swappable models).', 'Wire in RAG Engine retrieval node to fetch context rules.'] },
                { phase: 4, title: 'Action Tools & Guardrails', weeks: 'W7-8', tasks: ['Build stateless API tooling for Stripe & Shopify.', 'Implement output tracking into Zendesk & Salesforce CRM endpoints.', 'Develop the Confidence Evaluator (Auto-Resolve vs Draft vs Escalate).'] },
                { phase: 5, title: 'Output & Comprehensive Testing', weeks: 'W9', tasks: ['Exhaustive unit tests and mocked external APIs integration.', 'Build React Dashboard to view metrics & drafted tickets.', 'End-to-End simulation testing across all Dockerized containers.'] }
              ].map((step, idx) => (
                <div key={idx} className="bg-white border border-[#1a1a1a] p-6 relative md:ml-12">
                  <div className="hidden md:flex absolute -left-12 top-6 w-12 items-center justify-start">
                    <div className="w-2 h-2 rounded-full border border-[#1a1a1a] bg-white z-10 mx-[-4px]"></div>
                    <div className="h-px bg-[#1a1a1a] opacity-20 w-full"></div>
                  </div>
                  <div className="absolute top-0 right-0 bg-[#1a1a1a] text-white mono px-2 py-0.5 text-[9px]">PHASE_{String(step.phase).padStart(2, '0')}</div>
                  <div className="flex justify-between items-end mb-4">
                    <h3 className="text-xl font-bold serif italic">{step.title}</h3>
                    <span className="mono text-[10px] opacity-50 uppercase">{step.weeks}</span>
                  </div>
                  <div className="line-accent mt-0 mb-4"></div>
                  <ul className="space-y-3">
                    {step.tasks.map((task, tidx) => (
                      <li key={tidx} className="text-sm font-mono opacity-80 flex items-start">
                        <span className="mr-3 mt-1">-</span>
                        <span>{task}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="flex h-screen bg-[#f9f9f7] text-[#1a1a1a] font-sans selection:bg-[#1a1a1a] selection:text-white">
      {/* Sidebar */}
      <div 
        className={`${isSidebarOpen ? 'w-64' : 'w-0 -translate-x-full'} transition-all duration-300 ease-in-out border-r border-[#1a1a1a] bg-white flex flex-col pt-16 sm:pt-0 shrink-0`}
      >
        <div className="p-8 flex-1 flex flex-col justify-between">
          <div>
            <div className="mb-12">
              <span className="mono uppercase opacity-60 mb-2 block">Index</span>
              <div className="line-accent"></div>
            </div>
            <nav className="space-y-6">
              {SECTIONS.map((item, index) => (
                <button
                  key={item.id}
                  onClick={() => setActiveSection(item.id)}
                  className={`w-full group cursor-pointer flex items-center text-left ${activeSection === item.id ? 'opacity-100' : 'opacity-50 hover:opacity-100'}`}
                >
                  <span className="text-[10px] mono mr-4">{String(index + 1).padStart(2, '0')}</span>
                  <span className={`font-bold text-sm uppercase tracking-wider group-hover:italic ${
                    activeSection === item.id ? 'underline italic' : ''
                  }`}>
                    {item.title}
                  </span>
                </button>
              ))}
            </nav>
          </div>
          <div className="mt-8 pt-6 border-t border-[#1a1a1a]">
            <p className="text-[9px] mono leading-tight opacity-70">CONFIDENTIAL PROPERTY. NO UNAUTHORIZED REPRODUCTION.</p>
          </div>
        </div>
      </div>

      {/* Main Content Pane */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden relative">
        {/* Header */}
        <header className="bg-[#f9f9f7] px-8 sm:px-12 pt-8 pb-4 flex justify-between items-end flex-shrink-0 relative z-10">
          <div className="flex items-center">
            <button
              onClick={() => setIsSidebarOpen(!isSidebarOpen)}
              className="mr-6 opacity-50 hover:opacity-100 focus:outline-none transition-opacity bg-transparent"
            >
              <Menu className="w-6 h-6" />
            </button>
            <div className="flex flex-col">
              <span className="mono uppercase opacity-60 mb-1">Documentation — v2.4.0</span>
              <div className="flex items-center gap-4">
                <h1 className="text-xl font-bold tracking-tight uppercase italic serif m-0">Support Agent MVP</h1>
                <button 
                  onClick={handleDownload}
                  className="hidden sm:flex items-center px-2 py-1 border border-[#1a1a1a] text-[#1a1a1a] hover:bg-[#1a1a1a] hover:text-white transition-colors mono text-[9px] uppercase font-bold"
                  title="Download Raw Markdown"
                >
                  <Download className="w-3 h-3 justify-center mr-1.5" /> MD
                </button>
              </div>
            </div>
          </div>
          <div className="text-right hidden sm:block">
            <p className="mono font-bold m-0">REF: SPEC-AG-9902</p>
            <p className="text-[10px] opacity-50 mono m-0">ISSUED: CURR_QTR</p>
          </div>
        </header>
        <div className="px-8 sm:px-12 w-full"><div className="line-accent my-0"></div></div>

        {/* Content Area */}
        <main className="flex-1 overflow-y-auto px-8 sm:px-12 py-8 relative">
          <div className="max-w-4xl">
            {renderContent()}
          </div>
          <div className="max-w-4xl mt-24 pt-4 border-t border-[#1a1a1a] flex justify-between items-center text-[#1a1a1a]">
            <div className="mono text-[10px]">FILE: TECH_SPECS_MVP_REV01.DOCX</div>
            <div className="text-xl font-bold serif tracking-tighter opacity-80">AGENT // 01</div>
          </div>
        </main>
      </div>
    </div>
  );
}
