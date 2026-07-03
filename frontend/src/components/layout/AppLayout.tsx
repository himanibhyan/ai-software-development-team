import { useState, useCallback } from 'react';
import { Outlet } from 'react-router-dom';
import { Menu, Bell, Terminal, Search } from 'lucide-react';
import { Sidebar } from './Sidebar';
import { Button } from '@/components/ui/button';

export function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const handleNewProject = useCallback(() => {
    const el = document.getElementById('new-project-section');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  }, []);

  return (
    <div className="flex h-screen overflow-hidden bg-background text-foreground">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onNewProject={handleNewProject}
      />
      <div className="flex-1 flex flex-col overflow-hidden min-w-0">
        <header className="flex items-center justify-between h-16 px-6 border-b border-outline-variant bg-background/80 backdrop-blur-md sticky top-0 z-40">
          <div className="flex items-center gap-6">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden text-on-surface-variant"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="h-5 w-5" />
            </Button>
            <h2 className="text-headline-md font-bold text-primary hidden sm:block">
              DevOS Dashboard
            </h2>
          </div>

          <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center bg-surface-container-low/50 border border-outline-variant rounded-md px-3 py-1.5">
              <Search className="h-4 w-4 text-outline mr-2" />
              <input
                className="bg-transparent border-none focus:ring-0 text-body-sm text-on-surface-variant placeholder:text-outline-variant w-48 outline-none"
                placeholder="Search commands..."
                type="text"
              />
            </div>
            <button className="text-on-surface-variant hover:text-on-surface transition-opacity">
              <Bell className="h-5 w-5" />
            </button>
            <button className="text-on-surface-variant hover:text-on-surface transition-opacity">
              <Terminal className="h-5 w-5" />
            </button>
            <Button
              variant="default"
              className="bg-primary text-on-primary font-body-md text-body-sm px-4 py-1.5 hover:opacity-90 shadow-md shadow-primary/10"
            >
              Deploy
            </Button>
            <div className="w-8 h-8 rounded-full overflow-hidden border border-outline-variant bg-surface-container-high flex items-center justify-center">
              <span className="text-code-label text-on-surface-variant">U</span>
            </div>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto custom-scrollbar">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
