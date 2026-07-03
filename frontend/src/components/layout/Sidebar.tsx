import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  History,
  Sparkles,
  X,
  FileText,
  HelpCircle,
  Plus,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const navLinks = [
  { to: '/', label: 'Metrics', icon: LayoutDashboard },
  { to: '/history', label: 'Projects', icon: History },
  { to: '/pipelines', label: 'Pipelines', icon: Sparkles },
];

const bottomLinks = [
  { to: '/docs', label: 'Docs', icon: FileText },
  { to: '/support', label: 'Support', icon: HelpCircle },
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
          'w-64 border-r border-outline-variant bg-surface/80 backdrop-blur-xl flex flex-col h-screen shrink-0 p-4',
          'fixed inset-y-0 left-0 z-50 transition-transform duration-200 lg:static lg:translate-x-0',
          isOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-headline-sm font-bold text-on-surface">
                Architect AI
              </h1>
              <p className="text-[10px] text-on-surface-variant tracking-widest uppercase">
                Enterprise Suite
              </p>
            </div>
            <button
              onClick={onClose}
              className="lg:hidden p-1 rounded-md hover:bg-surface-container-high text-on-surface-variant"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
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
                  'flex items-center gap-3 px-3 py-2 rounded-md text-body-sm transition-colors',
                  isActive
                    ? 'text-primary font-bold border-r-2 border-primary bg-surface-container-high'
                    : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface'
                )
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </nav>

        <button
          onClick={() => {
            onClose();
            navigate('/');
            setTimeout(onNewProject, 100);
          }}
          className="mt-4 bg-primary text-on-primary font-body-md text-body-md py-2 px-4 rounded-md flex items-center justify-center gap-2 hover:opacity-90 active:scale-95 transition-all shadow-lg shadow-primary/20"
        >
          <Plus className="h-[18px] w-[18px]" />
          New Project
        </button>

        <div className="mt-auto pt-4 border-t border-outline-variant space-y-1">
          {bottomLinks.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              onClick={onClose}
              className="flex items-center gap-3 px-3 py-2 text-body-sm text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors rounded-md"
            >
              <Icon className="h-4 w-4 shrink-0" />
              {label}
            </NavLink>
          ))}
        </div>
      </aside>
    </>
  );
}
