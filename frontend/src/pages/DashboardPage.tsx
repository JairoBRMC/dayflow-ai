import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/useAuth";

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `border-b-2 pb-0.5 text-sm font-medium transition-colors ${
        isActive
            ? "border-violet-600 text-zinc-900 dark:border-violet-400 dark:text-zinc-50"
            : "border-transparent text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-50"
    }`;

// Shell autenticado: cabecera (usuario + logout), navegación entre secciones, y
// el <Outlet /> donde App.tsx monta la página activa (tareas, calendario, objetivos,
// estadísticas, chat).
export function DashboardPage() {
    const { user, logout } = useAuth();

    return (
        <div className="mx-auto max-w-5xl p-6">
            <header className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-zinc-200 pb-4 dark:border-zinc-800">
                <nav className="flex gap-4">
                    <NavLink to="/" end className={navLinkClass}>
                        Tareas
                    </NavLink>
                    <NavLink to="/calendar" className={navLinkClass}>
                        Calendario
                    </NavLink>
                    <NavLink to="/goals" className={navLinkClass}>
                        Objetivos
                    </NavLink>
                    <NavLink to="/stats" className={navLinkClass}>
                        Estadísticas
                    </NavLink>
                    <NavLink to="/chat" className={navLinkClass}>
                        Chat
                    </NavLink>
                </nav>
                <div className="flex items-center gap-3">
                    <span className="text-sm text-zinc-500 dark:text-zinc-400">Hola, {user?.email}</span>
                    <button
                        type="button"
                        onClick={logout}
                        className="rounded-md border border-zinc-300 px-3 py-1.5 text-sm text-zinc-700 hover:bg-zinc-100 dark:border-zinc-700 dark:text-zinc-200 dark:hover:bg-zinc-800"
                    >
                        Cerrar sesión
                    </button>
                </div>
            </header>
            <main>
                <Outlet />
            </main>
        </div>
    );
}
