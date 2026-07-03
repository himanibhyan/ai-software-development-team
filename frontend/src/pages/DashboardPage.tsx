import { useState } from 'react';
import { useCreateProject } from '@/hooks/useCreateProject';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Sparkles, Loader2, CheckCircle2, ArrowUpRight } from 'lucide-react';
import { AGENT_LABELS, AGENT_ORDER } from '@/lib/types';

const AGENT_CARD_CONFIG = [
  { border: 'border-l-primary', iconColor: 'text-primary', bgBar: 'bg-primary' },
  { border: 'border-l-tertiary', iconColor: 'text-tertiary', bgBar: 'bg-tertiary' },
  { border: 'border-l-secondary', iconColor: 'text-secondary', bgBar: 'bg-secondary' },
  { border: 'border-l-outline', iconColor: 'text-outline', bgBar: 'bg-outline' },
  { border: 'border-l-primary-container', iconColor: 'text-primary-container', bgBar: 'bg-primary-container' },
  { border: 'border-l-secondary-container', iconColor: 'text-secondary-container', bgBar: 'bg-secondary-container' },
];

const AGENT_GRAPH_NODES = [
  { x: 200, y: 100, label: 'ARCH', color: '#b0c6ff', delay: '0s' },
  { x: 400, y: 200, label: 'DEV', color: '#4edea3', delay: '-1s' },
  { x: 600, y: 150, label: 'TEST', color: '#d0bcff', delay: '-2s' },
  { x: 200, y: 300, label: 'DOCS', color: '#568dff', delay: '-3s' },
  { x: 600, y: 300, label: 'PM', color: '#b0c6ff', delay: '-4s' },
];

const GRAPH_LINES = [
  { d: 'M200,100 L400,200', gradient: 'url(#grad1)' },
  { d: 'M400,200 L600,150', gradient: 'url(#grad2)' },
  { d: 'M400,200 L200,300', gradient: 'url(#grad3)' },
  { d: 'M600,150 L600,300', gradient: 'url(#grad4)' },
];

const METRIC_BARS = [
  { h: '40%', delay: '0.1s' },
  { h: '60%', delay: '0.2s' },
  { h: '55%', delay: '0.3s' },
  { h: '80%', delay: '0.4s' },
  { h: '70%', delay: '0.5s' },
  { h: '84%', delay: '0.6s', active: true },
  { h: '5%', delay: '0s', empty: true },
  { h: '5%', delay: '0s', empty: true },
];

const UPCOMING_TASKS = [
  { title: 'Implement Redis Caching', priority: 'High', assignee: 'Developer, PM', priorityClass: 'bg-primary/10 text-primary border-primary/20' },
  { title: 'Documentation Audit', priority: 'Med', assignee: 'Doc Gen', priorityClass: 'bg-outline-variant/30 text-outline' },
  { title: 'Edge Case Testing v2', priority: 'Critical', assignee: 'Tester', priorityClass: 'bg-tertiary/10 text-tertiary border-tertiary/20' },
];

const TIMELINE_AGENTS = [
  { name: 'Arch', barClass: 'bg-primary', bars: [{ left: '10%', w: '30%' }, { left: '60%', w: '15%', dim: true }] },
  { name: 'Dev_01', barClass: 'bg-tertiary', bars: [{ left: '25%', w: '45%' }] },
  { name: 'Test_S', barClass: 'bg-secondary', bars: [{ left: '40%', w: '20%' }, { left: '70%', w: '25%' }] },
  { name: 'Doc_A', barClass: 'bg-primary-container', bars: [{ left: '10%', w: '80%', dim: true }] },
];

const AGENT_LOG = [
  { level: 'info', text: 'Architect pushed schema.graphql', icon: 'text-tertiary', tag: '[INFO]' },
  { level: 'sync', text: 'Developer pulling changes...', icon: 'text-primary', tag: '[SYNC]' },
  { level: 'task', text: 'Tester generating test suite v4.2', icon: 'text-secondary', tag: '[TASK]' },
  { level: 'info', text: 'Documentation syncing with Architect', icon: 'text-tertiary', tag: '[INFO]' },
  { level: 'ping', text: 'Heartbeat signal 200ms', icon: 'text-outline', tag: '[PING]', dim: true },
];

export default function DashboardPage() {
  const [idea, setIdea] = useState('');
  const [constraintsText, setConstraintsText] = useState('');
  const mutation = useCreateProject();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!idea.trim()) return;

    let constraints: Record<string, unknown> | undefined;
    if (constraintsText.trim()) {
      try {
        constraints = JSON.parse(constraintsText.trim());
      } catch {
        return;
      }
    }

    mutation.mutate({ idea: idea.trim(), constraints });
  };

  return (
    <div className="space-y-6 p-6">
      {/* Agent Pipeline Cards */}
      <section className="grid grid-cols-6 gap-3">
        {AGENT_ORDER.map((agent, i) => {
          const cfg = AGENT_CARD_CONFIG[i];
          const label = AGENT_LABELS[agent];
          return (
            <div
              key={agent}
              className={`glass-panel p-3 rounded-lg ${cfg.border} flex flex-col gap-2`}
            >
              <div className="flex justify-between items-start">
                <Sparkles className={`h-4 w-4 ${cfg.iconColor}`} />
                <div className="status-pulse pl-4 text-[10px] text-tertiary uppercase font-bold tracking-tighter">
                  Active
                </div>
              </div>
              <div className="mt-1">
                <h4 className="text-[14px] font-semibold text-on-surface">
                  {label.split(' ')[0]}
                </h4>
                <p className="text-[11px] text-on-surface-variant truncate">
                  Processing...
                </p>
              </div>
              <div className="w-full bg-surface-container-high h-1 rounded-full mt-1 overflow-hidden">
                <div className={`${cfg.bgBar} h-full w-[45%] transition-all duration-1000`} />
              </div>
            </div>
          );
        })}
      </section>

      {/* Main Content: Graph + Metrics */}
      <div className="grid grid-cols-12 gap-6">
        {/* Agent Communication Graph */}
        <div className="col-span-8 glass-panel rounded-xl overflow-hidden relative min-h-[450px]">
          <div className="absolute top-4 left-4 z-10">
            <h3 className="text-headline-sm text-on-surface">Agent Communication Graph</h3>
            <p className="text-body-sm text-on-surface-variant">Real-time collaboration flux</p>
          </div>
          <div
            className="absolute inset-0 opacity-10"
            style={{ backgroundImage: 'radial-gradient(#424655 0.5px, transparent 0.5px)', backgroundSize: '24px 24px' }}
          />
          <svg className="absolute inset-0 w-full h-full" viewBox="0 0 800 400">
            {GRAPH_LINES.map((line, i) => (
              <path
                key={i}
                className="agent-line opacity-50"
                d={line.d}
                fill="none"
                stroke={line.gradient}
                strokeWidth="1.5"
              />
            ))}
            <defs>
              <linearGradient id="grad1" x1="0%" x2="100%" y1="0%" y2="100%">
                <stop offset="0%" stopColor="#b0c6ff" stopOpacity="1" />
                <stop offset="100%" stopColor="#4edea3" stopOpacity="1" />
              </linearGradient>
              <linearGradient id="grad2" x1="0%" x2="100%" y1="0%" y2="100%">
                <stop offset="0%" stopColor="#4edea3" stopOpacity="1" />
                <stop offset="100%" stopColor="#d0bcff" stopOpacity="1" />
              </linearGradient>
              <linearGradient id="grad3" x1="0%" x2="100%" y1="0%" y2="100%">
                <stop offset="0%" stopColor="#4edea3" stopOpacity="1" />
                <stop offset="100%" stopColor="#568dff" stopOpacity="1" />
              </linearGradient>
              <linearGradient id="grad4" x1="0%" x2="100%" y1="0%" y2="100%">
                <stop offset="0%" stopColor="#d0bcff" stopOpacity="1" />
                <stop offset="100%" stopColor="#b0c6ff" stopOpacity="1" />
              </linearGradient>
            </defs>
            {AGENT_GRAPH_NODES.map((node, i) => (
              <g key={i} className="floating-node" style={{ animationDelay: node.delay }}>
                <g transform={`translate(${node.x},${node.y})`}>
                  <circle fill="#1A1A1A" r={node.label === 'DEV' ? 35 : node.label === 'PM' ? 30 : node.label === 'TEST' ? 28 : 25} stroke={node.color} strokeWidth="2" />
                  <text
                    fill={node.color}
                    fontFamily="JetBrains Mono"
                    fontSize={node.label === 'DEV' ? 14 : 12}
                    textAnchor="middle"
                    y="5"
                  >
                    {node.label}
                  </text>
                </g>
              </g>
            ))}
          </svg>

          {/* Mini Terminal Log */}
          <div className="absolute bottom-4 right-4 w-72 h-40 glass-panel rounded border border-outline-variant/30 p-2 overflow-hidden flex flex-col font-mono text-code-label">
            <div className="flex justify-between items-center mb-1 text-outline">
              <span>AGENT_COMM_LOG</span>
              <span className="w-1.5 h-1.5 rounded-full bg-tertiary shadow-[0_0_8px_#4edea3]" />
            </div>
            <div className="flex-1 space-y-1 text-[10px]">
              {AGENT_LOG.map((entry, i) => (
                <p key={i} className={`text-on-surface-variant ${entry.dim ? 'opacity-50' : ''}`}>
                  <span className={entry.icon}>{entry.tag}</span> {entry.text}
                </p>
              ))}
            </div>
          </div>
        </div>

        {/* Real-time Metrics Panel */}
        <div className="col-span-4 space-y-6">
          <div className="glass-panel rounded-xl p-4 flex flex-col gap-4">
            <h3 className="text-headline-sm text-[16px] text-on-surface flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              Real-time Metrics
            </h3>
            {/* Token Usage */}
            <div className="space-y-2">
              <div className="flex justify-between text-body-sm">
                <span className="text-on-surface-variant">Token Usage</span>
                <span className="text-on-surface font-mono">842k / 1M</span>
              </div>
              <div className="relative h-12 flex items-end">
                <div className="flex-1 flex gap-1 h-8">
                  {METRIC_BARS.map((bar, i) => (
                    <div
                      key={i}
                      className={`flex-1 rounded-t-sm bar-grow ${bar.empty ? 'bg-surface-container-high' : bar.active ? 'bg-primary relative' : 'bg-primary/20'}`}
                      style={{
                        height: bar.h,
                        animationDelay: bar.delay,
                      }}
                    >
                      {bar.active && (
                        <div className="absolute -top-1 left-1/2 -translate-x-1/2 w-1.5 h-1.5 bg-primary rounded-full blur-[2px] animate-pulse" />
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </div>
            {/* Code Velocity */}
            <div className="space-y-2 border-t border-outline-variant pt-4">
              <div className="flex justify-between text-body-sm">
                <span className="text-on-surface-variant">Code Gen Velocity</span>
                <span className="text-tertiary font-mono">+12.4% <ArrowUpRight className="h-3 w-3 inline" /></span>
              </div>
              <div className="h-16 w-full relative">
                <svg className="w-full h-full" viewBox="0 0 200 60">
                  <path
                    className="chart-draw"
                    d="M0,50 Q20,40 40,45 T80,20 T120,35 T160,10 T200,25"
                    fill="none"
                    stroke="#4edea3"
                    strokeWidth="2"
                  />
                  <path
                    d="M0,50 Q20,40 40,45 T80,20 T120,35 T160,10 T200,25 V60 H0 Z"
                    fill="url(#velocityGrad)"
                    opacity="0.1"
                  />
                  <defs>
                    <linearGradient id="velocityGrad" x1="0" x2="0" y1="0" y2="1">
                      <stop offset="0%" stopColor="#4edea3" />
                      <stop offset="100%" stopColor="#4edea3" stopOpacity="0" />
                    </linearGradient>
                  </defs>
                </svg>
              </div>
            </div>
            {/* Deployment Stepper */}
            <div className="space-y-3 border-t border-outline-variant pt-4">
              <h4 className="text-code-label uppercase text-outline font-mono">Latest Deployment</h4>
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-tertiary flex items-center justify-center">
                    <CheckCircle2 className="h-3 w-3 text-on-tertiary" />
                  </div>
                  <div className="flex-1 border-b border-dashed border-outline-variant pb-1">
                    <p className="text-body-sm text-on-surface">Build Succeeded</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full bg-tertiary flex items-center justify-center">
                    <CheckCircle2 className="h-3 w-3 text-on-tertiary" />
                  </div>
                  <div className="flex-1 border-b border-dashed border-outline-variant pb-1">
                    <p className="text-body-sm text-on-surface">Safety Check Passed</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-5 h-5 rounded-full border-2 border-primary animate-pulse shadow-[0_0_10px_rgba(176,198,255,0.4)]" />
                  <div className="flex-1 pb-1">
                    <p className="text-body-sm text-primary">Pushing to Edge...</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Task Queue + Execution Timeline */}
      <section className="grid grid-cols-12 gap-6 h-64">
        {/* Upcoming Tasks */}
        <div className="col-span-4 glass-panel rounded-xl flex flex-col overflow-hidden">
          <div className="p-4 border-b border-outline-variant bg-surface-container-low/50 flex justify-between items-center">
            <h3 className="text-headline-sm text-[16px] text-on-surface">Upcoming Tasks</h3>
            <span className="text-body-sm text-outline">12 Pending</span>
          </div>
          <div className="flex-1 overflow-y-auto custom-scrollbar">
            <div className="divide-y divide-outline-variant/30">
              {UPCOMING_TASKS.map((task, i) => (
                <div key={i} className="p-3 hover:bg-surface-container-high/40 transition-colors cursor-pointer group">
                  <div className="flex justify-between items-start">
                    <p className="text-body-sm font-semibold text-on-surface">{task.title}</p>
                    <span className={`text-[10px] px-1.5 rounded border ${task.priorityClass}`}>
                      {task.priority}
                    </span>
                  </div>
                  <p className="text-[11px] text-on-surface-variant mt-1">Assigned to: {task.assignee}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
        {/* Execution Timeline */}
        <div className="col-span-8 glass-panel rounded-xl flex flex-col overflow-hidden">
          <div className="p-4 border-b border-outline-variant bg-surface-container-low/50 flex justify-between items-center">
            <h3 className="text-headline-sm text-[16px] text-on-surface">Execution Timeline</h3>
            <div className="flex gap-4 text-outline font-mono text-code-label">
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-primary shadow-[0_0_5px_#b0c6ff]" /> Logic</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-tertiary shadow-[0_0_5px_#4edea3]" /> Review</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-secondary shadow-[0_0_5px_#d0bcff]" /> QA</span>
            </div>
          </div>
          <div className="flex-1 p-4 font-mono text-code-label">
            <div className="space-y-4">
              <div className="flex border-b border-outline-variant/30 pb-1 text-outline">
                <div className="w-24">Agent</div>
                <div className="flex-1 grid grid-cols-6 text-center">
                  <span>08:00</span><span>09:00</span><span>10:00</span><span>11:00</span><span>12:00</span><span>13:00</span>
                </div>
              </div>
              {TIMELINE_AGENTS.map((agent, i) => (
                <div key={i} className="flex items-center">
                  <div className="w-24 text-on-surface-variant">{agent.name}</div>
                  <div className="flex-1 relative h-4 bg-surface-container-high/50 rounded-full overflow-hidden">
                    {agent.bars.map((bar, j) => (
                      <div
                        key={j}
                        className={`absolute h-full rounded-full ${bar.dim ? `${agent.barClass}/40` : agent.barClass} shadow-[0_0_8px_rgba(176,198,255,0.4)]`}
                        style={{ left: bar.left, width: bar.w }}
                      />
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* New Project Form */}
      <div id="new-project-section">
        <Card glass className="max-w-3xl mx-auto">
          <CardHeader>
            <CardTitle>Generate a Software Project</CardTitle>
            <CardDescription>
              Describe your software idea and let the AI development team build it for you.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="space-y-2">
                <label className="text-body-sm text-on-surface-variant">Idea</label>
                <Textarea
                  placeholder="A microservice-based task management system with real-time collaboration..."
                  value={idea}
                  onChange={(e) => setIdea(e.target.value)}
                  rows={5}
                  className="resize-y min-h-[120px] bg-[#000] border-outline-variant text-on-surface placeholder:text-outline-variant focus:border-primary focus:ring-1 focus:ring-primary font-mono text-sm"
                />
                {mutation.isError && (
                  <p className="text-body-sm text-error mt-2">
                    {mutation.error?.message || 'Failed to create project'}
                  </p>
                )}
                {mutation.data && (
                  <p className="text-body-sm text-tertiary mt-2">
                    Project created! Redirecting to monitor...
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <label className="text-body-sm text-on-surface-variant">Constraints (optional)</label>
                <Textarea
                  placeholder='{"tech_stack": "Python, FastAPI, PostgreSQL", "ui_framework": "React"}'
                  value={constraintsText}
                  onChange={(e) => setConstraintsText(e.target.value)}
                  rows={3}
                  className="resize-y font-mono text-sm bg-[#000] border-outline-variant text-on-surface placeholder:text-outline-variant focus:border-primary focus:ring-1 focus:ring-primary"
                />
                {constraintsText.trim() && (
                  (() => {
                    try {
                      JSON.parse(constraintsText.trim());
                      return <p className="text-xs text-tertiary mt-1">Valid JSON</p>;
                    } catch {
                      return <p className="text-xs text-error mt-1">Invalid JSON</p>;
                    }
                  })()
                )}
              </div>

              <Button
                type="submit"
                size="lg"
                variant="gradient"
                className="w-full gap-2"
                disabled={mutation.isPending || idea.trim().length < 10}
              >
                {mutation.isPending ? (
                  <Loader2 className="h-5 w-5 animate-spin" />
                ) : (
                  <Sparkles className="h-5 w-5" />
                )}
                {mutation.isPending ? 'Generating...' : 'Generate Project'}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      {/* System Status Footer */}
      <div className="h-8 border-t border-outline-variant bg-surface/90 backdrop-blur-md flex items-center px-4 justify-between font-mono text-code-label text-outline rounded-b-lg">
        <div className="flex gap-4">
          <span><span className="text-tertiary">●</span> CPU: 12%</span>
          <span><span className="text-primary">●</span> MEM: 4.2GB</span>
          <span><span className="text-secondary">●</span> LATENCY: 42ms</span>
        </div>
        <div className="flex items-center gap-2">
          <span>CLUSTER: us-east-prod-01</span>
          <CheckCircle2 className="h-3 w-3 text-tertiary" />
        </div>
      </div>
    </div>
  );
}
