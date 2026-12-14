import React from "react";
import {
  ChevronLeft,
  ChevronRight,
  Compass,
  Cpu,
  LayoutDashboard,
  Menu,
  X,
} from "lucide-react";

const NAV_ITEMS = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: LayoutDashboard,
    badge: null,
  },
  {
    id: "simulation",
    label: "Simulation",
    icon: Cpu,
    badge: null,
  },
  {
    id: "strategy",
    label: "Race Strategy",
    icon: Compass,
    badge: null,
  },
];

export default function SidebarNav({
  activeTab,
  onSelectTab,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onToggleMobile,
  simulationStatus,
}) {
  const isSimActive =
    simulationStatus === "RUNNING" ||
    simulationStatus === "PAUSED" ||
    simulationStatus === "STARTING";

  const renderNavItems = (isCompact) => (
    <nav className="space-y-1.5 px-2.5" aria-label="Primary Navigation">
      {NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        const isActive = activeTab === item.id;
        return (
          <button
            key={item.id}
            type="button"
            onClick={() => {
              onSelectTab(item.id);
              if (mobileOpen) onToggleMobile(false);
            }}
            data-testid={`nav-${item.id}`}
            aria-current={isActive ? "page" : undefined}
            title={isCompact ? item.label : undefined}
            className={`w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-semibold tracking-wide transition border ${
              isActive
                ? "bg-gradient-to-r from-cyan-500/20 to-indigo-500/20 text-cyan-200 border-cyan-400/40 shadow-sm"
                : "text-slate-400 hover:text-slate-100 hover:bg-slate-800/50 border-transparent"
            } ${isCompact ? "justify-center px-2" : "justify-between"}`}
          >
            <span className="flex items-center gap-2.5 min-w-0">
              <Icon
                className={`h-4 w-4 shrink-0 ${
                  isActive ? "text-cyan-300" : "text-slate-400"
                }`}
              />
              {!isCompact && <span className="truncate">{item.label}</span>}
            </span>

            {!isCompact && item.id === "simulation" && isSimActive && (
              <span
                className={`h-2 w-2 rounded-full ${
                  simulationStatus === "PAUSED"
                    ? "bg-orange-400"
                    : "bg-cyan-400 animate-pulse"
                }`}
                title={`Simulation ${simulationStatus}`}
              />
            )}

            {!isCompact && item.badge && (
              <span className="rounded bg-indigo-500/15 border border-indigo-400/30 px-1.5 py-0.5 text-[10px] font-mono text-indigo-300">
                {item.badge}
              </span>
            )}
          </button>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Mobile Top Bar */}
      <div className="lg:hidden flex items-center justify-between px-4 py-3 bg-[#070c17] border-b border-slate-800/80">
        <div className="flex items-center gap-2">
          <span className="text-xs font-bold uppercase tracking-widest text-cyan-300">
            GT3 RaceOps
          </span>
          <span className="text-[11px] font-mono text-slate-400">APEX-01</span>
        </div>
        <button
          type="button"
          onClick={() => onToggleMobile(!mobileOpen)}
          aria-label="Toggle navigation menu"
          className="rounded-lg border border-slate-700 bg-slate-900 p-1.5 text-slate-300 hover:text-white"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="lg:hidden bg-[#070c17] border-b border-slate-800 py-3">
          {renderNavItems(false)}
        </div>
      )}

      {/* Desktop Left Vertical Sidebar */}
      <aside
        data-testid="left-sidebar"
        className={`hidden lg:flex flex-col shrink-0 bg-[#070c17] border-r border-slate-800/80 transition-all duration-200 ${
          collapsed ? "w-[72px]" : "w-60"
        }`}
      >
        <div className="flex items-center justify-between px-3.5 py-4 border-b border-slate-800/70">
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-xs font-bold uppercase tracking-widest text-cyan-300 truncate">
                Apex Motorsport
              </div>
              <div className="text-[11px] font-mono text-slate-400">
                Control Center
              </div>
            </div>
          )}
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            data-testid="sidebar-collapse-btn"
            className="rounded-lg border border-slate-800 bg-slate-900/80 p-1.5 text-slate-400 hover:text-cyan-300 hover:border-cyan-500/40 transition mx-auto lg:mx-0"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        </div>

        <div className="flex-1 py-4">{renderNavItems(collapsed)}</div>

        {!collapsed && (
          <div className="border-t border-slate-800/70 px-4 py-3 text-[11px] text-slate-400">
            <div className="font-mono text-slate-300">APEX-01 • FIA GT3</div>
            <div className="mt-0.5 text-slate-500">Spa Endurance Platform</div>
          </div>
        )}
      </aside>
    </>
  );
}
