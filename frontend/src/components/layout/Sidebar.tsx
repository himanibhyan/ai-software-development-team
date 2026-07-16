import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  History,
  X,
  Plus,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const brandMark = (
  <svg width="24" height="24" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="2" y="2" width="28" height="28" rx="6" stroke="#6366f1" strokeWidth="2" />
    <rect x="10" y="10" width="12" height="12" rx="2" stroke="#6366f1" strokeWidth="1.5" opacity="0.6" />
  </svg>
);

const navLinks = [
  { to: '/', label: 'Home', icon: LayoutDashboard },
  { to: '/history', label: 'Projects', icon: History },
];

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  onNewProject: () => void;
}

export function Sidebar({ isOpen, onClose, onNewProject }: SidebarProps) {
  const navigate = useNavigate();

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={cn(
          'w-64 border-r border-border bg-background flex flex-col h-screen shrink-0 px-4 py-5',
          'fixed inset-y-0 left-0 z-50 transition-transform duration-200 lg:static lg:translate-x-0',
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            {brandMark}
            <span className="text-[15px] font-bold text-foreground tracking-tight">RELAY CODE</span>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden p-1 rounded hover:bg-surface-container-high text-muted-foreground"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1">
          {navLinks.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={onClose}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded text-sm transition-colors',
                  isActive
                    ? 'text-accent-foreground bg-surface-container-high font-medium'
                    : 'text-muted-foreground hover:text-foreground hover:bg-surface-container-high'
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>

        <div className="pt-4 border-t border-border">
          <button
            onClick={() => {
              onClose();
              navigate('/');
              setTimeout(onNewProject, 100);
            }}
            className="w-full bg-primary text-white text-sm font-medium py-2 px-4 rounded flex items-center justify-center gap-2 hover:bg-primary/90 transition-colors duration-200"
          >
            <Plus className="h-4 w-4" />
            New Project
          </button>
        </div>
      </aside>
    </>
  );
}
